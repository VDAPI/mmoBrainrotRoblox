"""Mglisty Rozstaj v02 (swiat.mglisty-rozstaj; v01.glb: this file's version of 2026-12-22): the Misty Crossroads of Mroczny Bór (Duskwood, lvl 20-45; area
duskwood_crossroads 30-36, fast EXP).

A misty hollow in the old forest where four ways meet: the main road west (to the Dusk Gate and the Meadows) and
east (to the Blood Cliffs), the village road north (over the Black Stream to the cult's village) and a narrow old
trail south-west. The clearing is a shallow bowl ringed by a forested bank 5-10 studs high; the roads leave it through
cuttings with rocky sides (four road mouths, each with a carved waystone and a lantern post). In the middle of the
trodden plaza, on a stone-kerbed island and a stepped plinth, stands the tall carved signpost-totem: an octagonal post
with painted bands, a carved bear face low down and an owl on top, and seven pointed arm boards that spiral up the
post (each arm at its own height, one-sided, tilted; never two at one level, so the post never makes a cross).
North-west on a rooty mound an old gnarled giant tree with buttress roots, a hollow with glowing mushrooms and a
broad dark crown. North-east a terrace cut into the bank with stone steps and a retaining wall carries a ring of
mossy standing stones (two snapped, one fallen) round a rune-carved hearth stone. South-west by the west road a
travellers' shelter (shingle roof, plank walls, bench, lantern, firewood, barrel) and a stone well with a lid and a
bucket (no winch, nothing hanging). Lantern posts along the roads, invented rune stones with faint cold-glowing
glyphs, roots, mushroom clusters, ferns and boulders. The south-east of the bowl and the plaza are left open for the
packs (serpents, cultists and wraiths of the area).

v02 (2026-12-24): the junction's landmark is the Stone Guide, a colossal hooded wayfarer (34 studs, its staff's cold
lantern at 47); the owl signpost, smaller, stands by the plaza; paved roads with milestones; cold lanterns; behind the
stone ring the cult's yard on the game's own ground (heights: teren_podworza.json): spiral floors, hooded watchers, the
heap of stolen lanterns, the elder's seat behind the Elite, a caravan's wreck by the east road.
2026-12-25 (after the critic): paved spiral floors with one cold line through both, the hooded throne, watchers of many
poses, the Guide's back and the rack's ropes, the four mouths at the ground's level, hidden faces culled (`cull_unseen`).
The same day, after its second score: no strokes or glyphs anywhere (they read as ogham), single round studs instead; the
yard's line dim, broken and overgrown, bright only in the last turn; a plain worn stone in the middle of each floor.
After its third score (87): every loose thing stands on what is under it (`surface`; `--props` lists the gaps), the
throne's sign a spiral without a stem, the moss in the yard's floor ragged and tufted.

Units: 1 Blender unit = 1 stud. Origin = the junction (the totem's foot) at road level. Blender +Y = game north
(-Z). Blender Z up, the GLB is Y up. One object per element group (rozstaj_<group>), each with its own material
slots, object origin = bottom centre; the 1-stud marker cube `world_misty_crossroads_01__ref` sits at the origin.
The model brings its own ground (the bowl, r 68): terrain must stay under it (see WPISY.md).

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234] [--nomist] [--props]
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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
MIST = '--nomist' not in argv
REF = 'world_misty_crossroads_01'
PREFIX = 'rozstaj_'

PAL = {
    # ground: moss, forest grass (style C), dirt road, trodden plaza, flagstones
    'mech': '#3F5A3A', 'mech2': '#4A6640', 'trawa': '#4E6C46', 'trawa2': '#3F6136', 'ziemia': '#5F5242',
    'droga': '#7A6A4E', 'droga2': '#64553F', 'plac': '#6F5F48', 'bruk': '#7E7B76', 'bruk2': '#6E6B66',
    # stone: grey-green standing stones, moss on stone, carved grooves, cold-glowing runes
    'kamien': '#6E7270', 'kamien2': '#5C6168', 'kamien3': '#7E807A', 'mech_k': '#4E6A3E', 'ryt': '#25292B',
    'runa': '#8FE0D0', 'zimne': '#A9E4F2', 'linia': '#5A7875',  # linia: the yard's line gone dim (not Neon)
    # wood: dark timber (style C), weathered grey boards, painted bands of the totem, shingles
    'drewno': '#5B3B26', 'drewno2': '#4A3020', 'belki': '#3B2A1F', 'deski': '#6E5038', 'stare': '#7E6A55',
    'stare2': '#6A5B4B', 'malowane': '#2F4652', 'czerwien': '#7A3A2E', 'ochra': '#B08A4A', 'gont': '#343B47',
    'gont2': '#2A3039', 'oczy': '#FFB35C', 'polana': '#8A6A4A', 'sloj': '#C9A574',
    # trees: bark, leaves (style C pines + dark broadleaf), dead wood
    'kora': '#3E3328', 'kora2': '#4A3D30', 'lisc': '#24442F', 'lisc2': '#2B4C35', 'lisc3': '#203C2A',
    'lisc4': '#34503A', 'igly': '#24442F', 'igly2': '#203C2A', 'martwe': '#4E463E', 'dziupla': '#141210',
    # mushrooms, ferns
    'grzyb': '#A8583A', 'grzyb2': '#D9C9A8', 'grzyb_sw': '#7FE0C8', 'paproc': '#3E6A3A', 'paproc2': '#4F7A44',
    # metal, fire, water, rope
    'metal': '#1E1E22', 'ogien': '#FFB35C', 'plomien': '#FF9A3C', 'plomien2': '#FFE2A0', 'woda': '#17585F',
    'lina': '#A8926A', 'plotno': '#8A8474', 'beczka': '#5E4632', 'obrecz': '#2A2826', 'worek': '#8E7E5E',
}
EMIT = {'zimne': 2.6, 'ogien': 3.2, 'plomien': 4.0, 'plomien2': 5.0, 'runa': 1.6, 'grzyb_sw': 1.4, 'oczy': 2.6}
ROUGH = {'woda': 0.08, 'metal': 0.5, 'malowane': 0.7, 'czerwien': 0.7, 'ochra': 0.7}
METAL = {'metal': 0.5}
CTX = {'c_ground': '#3F5A3A', 'c_ground2': '#3A4834', 'c_road': '#7A6A4E', 'c_trunk': '#2A221C',
       'c_fir': '#1C3326', 'c_fir2': '#1A2E23', 'c_leaf': '#223A28', 'c_hill': '#26303A', 'c_hill2': '#202834',
       'c_cliff': '#4A3432', 'c_cliff2': '#3E2C2C', 'c_man': '#C22A22', 'c_mist': '#AEB8CC'}
ALPHA = {'c_mist': 0.10}
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
LIGHTS = []
COLD = (0.5, 0.86, 1.0)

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


PROPS = []              # loose things: name, matrix, underside height, footprint half sizes (local), the group they belong to


class prop:
    """with prop(name, bottom, hx, hy): a loose thing standing on something; `--props` measures the gap under each."""

    def __init__(self, name, bottom, hx, hy, c=(0, 0, 0), rot=(0, 0, 0)):
        self.rec = (name, mtx(c, rot), bottom, hx, hy)

    def __enter__(self):
        global G
        self.g = G
        n, M, z, hx, hy = self.rec
        PROPS.append((n, XF @ M, z, hx, hy, G))
        if '--props' in argv:
            G = 'prop'

    def __exit__(self, *a):
        global G
        G = self.g


def check_props():
    """How far each loose thing's underside is over (+) or in (-) the highest surface under its footprint."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for g in BM:
        if g == 'prop':
            continue
        for b in BM[g].values():
            for f in b.faces:
                F.append(tuple(range(len(V), len(V) + len(f.verts))))
                V.extend(v.co.copy() for v in f.verts)
    tree = BVHTree.FromPolygons(V, F)
    for n, M, z, hx, hy, g in PROPS:
        up = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
        c = M @ Vector((0, 0, z))
        if up.z < 0.5:      # lying on its side: its lowest edge
            c = M.translation - Vector((0, 0, hx * M.to_scale().x))
        gaps = []
        for i in range(-2, 3):
            for k in range(-2, 3):
                p = M @ Vector((hx * i / 2, hy * k / 2, z)) if up.z >= 0.5 else c + Vector((i * 0.2, k * 0.2, 0))
                hit = tree.ray_cast(p + Vector((0, 0, 1.0)), Vector((0, 0, -1)), 9.0)[0]
                h = hit.z if hit else -99.0
                if math.hypot(p.x, p.y) > RMAX:
                    h = max(h, T(p.x, p.y))
                gaps.append(p.z - h)
        flag_ = '  <<<' if min(gaps) < -0.12 or min(gaps) > 0.12 else ''
        print('PROP %-10s %-12s (%7.1f, %7.1f, %5.2f) gap %.2f .. %.2f%s' % (n, g, c.x, c.y, c.z, min(gaps), max(gaps), flag_))


def surface(x, y, r=0.0, groups=('podworze',), under=60.0):
    """The highest thing already laid under a footprint of radius r (paving, slabs, the bowl's ground or the game's),
    looking down from the height `under`: what a loose thing stands on."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for b in [b for g in groups for b in BM.get(g, {}).values()]:
        for f in b.faces:
            if min((v.co.xy - Vector((x, y))).length for v in f.verts) < 12:
                F.append(tuple(range(len(V), len(V) + len(f.verts))))
                V.extend(v.co.copy() for v in f.verts)
    tree = BVHTree.FromPolygons(V, F) if F else None
    top = -99.0
    for q in (0.0, 0.5, 1.0):
        for i in range(8):
            px, py = x + q * r * math.cos(math.pi * i / 4), y + q * r * math.sin(math.pi * i / 4)
            hit = tree and tree.ray_cast(Vector((px, py, under)), Vector((0, 0, -1)))[0]
            top = max(top, T(px, py) if math.hypot(px, py) > RMAX else -99.0, hit.z if hit else -99.0)
    return top


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, c, s, rot=(0, 0, 0), keep=None):
    """`keep`: only these faces (0 -z, 1 +z, 2 -y, 3 +x, 4 +y, 5 -x), for signs lying on a stone's face."""
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bmesh.new()
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for k, f in enumerate(CUBE_F):
        if keep is None or k in keep:
            b.faces.new([vs[i] for i in f])
    for v in [v for v in vs if not v.link_faces]:
        b.verts.remove(v)
    merge(b, m)


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0), keep=None):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot, keep)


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


def mini_lantern(c, s=1.0, glass='zimne'):
    """A small lantern standing on its base: only the faces that can be seen (40 triangles)."""
    with place(c), scaled(s), prop('lantern', -0.58, 0.43, 0.43):
        box(glass, (0, 0, 0), (0.62, 0.62, 0.9), keep=(2, 3, 4, 5))
        box('metal', (0, 0, -0.5), (0.86, 0.86, 0.16), keep=(1, 2, 3, 4, 5))
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('metal', (sx * 0.33, sy * 0.33, 0), (0.13, 0.13, 0.95), keep=(3 if sx > 0 else 5, 4 if sy > 0 else 2))
        cyl('metal', (0, 0, 0.45), 0.62, 0.55, 4, 0.0, (0, 0, math.pi / 4))


def lantern(c, size=1.0, light=True, glass='zimne'):
    """A lantern standing on what is under it (nothing hangs): cold false light, warm only at the shelter."""
    mini_lantern(c, size, glass)
    if light:
        LIGHTS.append((tuple(XF @ Vector(c)), 240 * size * size, (1.0, 0.66, 0.34) if glass == 'ogien' else COLD))


def torch(c, h=5.0):
    x, y, z = c
    limb('kora', (x, y, z - 0.5), (x, y, z + h), 0.22, 0.17, 5)
    cyl('metal', (x, y, z + h - 0.2), 0.32, 0.5, 5, 0.42)
    flame((x, y, z + h + 0.25), 0.8)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + h + 1.0))), 260, (1.0, 0.55, 0.25)))


def barrel(c, h=3.0, r=1.15, rot=(0, 0, 0), lid='deski'):
    with prop('barrel', 0.0, r * 0.6, r * 0.6, c, rot):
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
    with prop('crate', -s / 2, s / 2, s / 2, c, rot):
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
    with prop('sack', 0.0, 0.5 * s, 0.5 * s, c, rot):
        blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 12, rot)
        cyl(m, (x, y, z + 1.6 * s), 0.35 * s, 0.6 * s, 5, 0.5 * s, rot)
        cyl('lina', (x, y, z + 1.65 * s), 0.38 * s, 0.14 * s, 5, None, rot)


def apple(c, s=0.42):
    x, y, z = c
    cyl('jablko', (x, y, z), s, s * 0.9, 5, s * 0.75)


def coin_heap(c, r, h, m='zloto'):
    cyl(m, c, r, h, 7, r * 0.25)




# ---------------------------------------------------------------- extra primitives
def stud(m, c, r, d=0.1, n=8, rot=(0, 0, 0)):
    """A single round stud on a stone's face, looking along +x (the signs are studs, never rows of strokes: those read as
    ogham or runes)."""
    M = mtx(c, rot)
    hull(m, [M @ Vector((x, q * math.cos(2 * math.pi * i / n), q * math.sin(2 * math.pi * i / n)))
             for x, q in ((-d, r * 1.1), (d, r * 0.75)) for i in range(n)])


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



# ---------------------------------------------------------------- the ground: a misty bowl with a bank, roads cut through
RMAX = 68.0
TX, TY = 34.0, 30.0        # the stone ring's terrace (top 3.2)
TERR = 3.2
TRX, TRY = -36.0, 27.0     # the giant tree on its mound
ROADS = [
    # name, half width, points (from the junction outwards)
    ('W', 6.0, [(0, 0), (-16, -1.0), (-32, -3.5), (-50, -7.5), (-74, -11)]),
    ('E', 6.0, [(0, 0), (16, -3.0), (32, -7.0), (50, -12.5), (74, -18)]),
    ('N', 5.0, [(0, 0), (4, 16), (9, 34), (15, 52), (16.4, 80)]),
    ('S', 3.0, [(0, 0), (-3, -14), (-8, -30), (-15, -48), (-23, -74)]),
]


# where the game's own roads run on past the mouths (Data/Areas/duskwood), how far the model's lies over them, the end
BEYOND = {'W': ([(-134, -6)], 80.0), 'E': ([(106, -18)], 84.0), 'N': ([(28, 120)], 80.0), 'S': ([(-24, -90)], 79.0)}


def sstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def noise2(x, y):
    return (math.sin(x * 0.071 + 1.3) * math.cos(y * 0.063 - 0.7) + 0.5 * math.sin(x * 0.17 - y * 0.13 + 2.1)
            + 0.3 * math.cos(x * 0.29 + y * 0.23)) / 1.8


def seg_dist(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def road_dist(x, y, road):
    pts = road[2]
    return min(seg_dist(x, y, pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def roadmask(x, y):
    m = 0.0
    for rd in ROADS:
        hw = rd[1]
        m = max(m, 1 - sstep(max(hw + 1.5, 7.0), hw + 8.0, road_dist(x, y, rd)))
    return m


def rim_h(a):
    return 6.6 + 1.8 * math.sin(3 * a + 0.5) + 1.0 * math.sin(5 * a + 1.9)


def H0(x, y):
    r = math.hypot(x, y)
    a = math.atan2(y, x)
    h = sstep(42, 58, r) * rim_h(a) * (1 - 0.9 * sstep(61, 68, r))
    h += 0.7 * noise2(x, y) * sstep(15, 24, r)
    t = 1 - sstep(14.5, 21, math.hypot(x - TX, y - TY))
    h = h * (1 - t) + TERR * t
    h += 2.3 * (1 - sstep(5, 15, math.hypot(x - TRX, y - TRY)))
    return max(h, -0.1)  # never level with the terrain 0.3 under it


def H(x, y):
    m = roadmask(x, y)
    return H0(x, y) * (1 - m)


def RH(x, y):
    """A road's own ground: the bowl's, from 62.5 out easing down to the game's terrain (no lip at the mouths)."""
    r = math.hypot(x, y)
    t = sstep(62.5, 66.0, r)
    return (H(x, y) * (1 - t) if t < 1 else 0.0) + (T(x, y) * t if t > 0 else 0.0)


def GH(x, y, edge=False):
    """The bowl's turf: `H`, in the mouths down to the terrain with the road; its outer edge tucked under the terrain."""
    m = roadmask(x, y)
    z = H(x, y) * (1 - m) + (RH(x, y) - 0.02) * m
    return min(z, T(x, y) - (0.3 if m > 0.2 else 0.12)) if edge else z


def ground():
    global G
    G = 'polana'
    rings = [13.6, 18.5] + [24.0 + 3 * k for k in range(15)] + [RMAX]  # (inside 13: the plaza's earth and the island)
    n = 66
    rr = random.Random(5)
    V = []
    for r in rings:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n + (math.pi / n if len(V) % 2 else 0)
            rj = r + (rr.uniform(-0.6, 0.6) if 4 < r < RMAX else 0)
            x, y = rj * math.cos(a), rj * math.sin(a)
            ring.append((x, y, GH(x, y, r == RMAX)))
        V.append(ring)

    def mat_at(pts):
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        zs = [p[2] for p in pts]
        r = math.hypot(cx, cy)
        if r < 16 or roadmask(cx, cy) > 0.45:
            return 'ziemia'
        span = max(math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) for i in range(len(pts)) for j in range(i))
        if (max(zs) - min(zs)) / max(span, 0.1) > 0.62:
            return ('kamien2', 'kamien', 'mech', 'kamien2', 'mech2')[int(abs(math.sin(cx * 12.9 + cy * 78.2)) * 4999) % 5]
        nz = noise2(cx * 1.7 + 11, cy * 1.7 - 5)
        return 'trawa' if nz > 0.25 else ('mech2' if nz > -0.2 else 'mech')

    for k in range(len(V) - 1):
        A, B = V[k], V[k + 1]
        for i in range(n):
            j = (i + 1) % n
            q = [A[i], B[i], B[j], A[j]]
            m = mat_at(q)
            poly(m, [A[i], B[i], B[j]])
            poly(m, [A[i], B[j], A[j]])
    # skirt under the outer edge (hides the seam to the terrain)
    E = V[-1]
    for i in range(n):
        j = (i + 1) % n
        poly('ziemia', [E[i], (E[i][0], E[i][1], E[i][2] - 2), (E[j][0], E[j][1], E[j][2] - 2), E[j]])


def resample(pts, step):
    out = []
    for i in range(len(pts) - 1):
        a, b = Vector((*pts[i], 0)), Vector((*pts[i + 1], 0))
        L = (b - a).length
        k = max(1, int(L / step))
        for s in range(k):
            out.append(a.lerp(b, s / k))
    out.append(Vector((*pts[-1], 0)))
    return out


def road_strip(m, pts, off0, off1, lift, r0, rmax, lift0=None):
    """`lift0`: the lift of the strip's off0 edge (a shoulder running into the ground); its last stud goes under."""
    P = [p for p in resample(pts, 3.2) if r0 <= p.length <= rmax]
    lift0 = lift if lift0 is None else lift0
    A, B = [], []
    for i, p in enumerate(P):
        q = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        nrm = Vector((-q.y, q.x, 0)).normalized()
        a = p + nrm * off0
        b = p + nrm * off1
        end = 0.32 if i == len(P) - 1 else 0.0
        A.append((a.x, a.y, RH(a.x, a.y) + lift0 - end))
        B.append((b.x, b.y, RH(b.x, b.y) + lift - end))
    strip(m, A, B, closed=False)


def roads():
    global G
    G = 'drogi'
    rr = random.Random(31)
    for name, hw, pts in ROADS:
        pts, out = pts + BEYOND[name][0], BEYOND[name][1]
        road_strip('droga', pts, -hw, 0, 0.14, 12.5, out)
        road_strip('droga', pts, 0, hw, 0.14, 12.5, out)
        road_strip('droga', pts, -hw - 1.6, -hw, 0.14, 61.0, out, -0.3)  # the shoulders run into the ground
        road_strip('droga', pts, hw + 1.6, hw, 0.14, 61.0, out, -0.3)
        if hw >= 5:
            for s in (-1, 1):
                road_strip('droga2', pts, s * hw * 0.32 - 0.5, s * hw * 0.32 + 0.5, 0.18, 15.5, out - 3)
    # the trodden plaza: a ragged earth disc over the junction
    n = 40
    loop = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 16.0 + 1.2 * math.sin(5 * a + 0.4) + rr.uniform(-0.5, 0.5)
        loop.append((r * math.cos(a), r * math.sin(a), 0.17))
    inner = [(6.9 * math.cos(2 * math.pi * i / n), 6.9 * math.sin(2 * math.pi * i / n), 0.17) for i in range(n)]
    strip('plac', loop, inner)
    # old flagstones worn into the plaza
    k = 0
    while k < 28:
        a = rr.uniform(0, 2 * math.pi)
        r = rr.uniform(8.2, 14.8)
        x, y = r * math.cos(a), r * math.sin(a)
        flag(x, y, 0.36 + rr.uniform(0, 0.06), rr.uniform(1.1, 1.8), 9450 + k, 'bruk' if k % 3 else 'bruk2')
        k += 1


# ---------------------------------------------------------------- the signpost-totem on its island
# arms: (direction in degrees, label paint, tilt); one arm per level, they spiral up the post
# every arm rises outwards (14-20 degrees), so two arms on opposite sides make a V with the post, never a cross bar
ARMS = [(187, 'stare', 16), (252, 'ochra', 12), (300, 'deski', 18), (346, 'malowane', 14), (30, 'stare2', 20),
        (74, 'czerwien', 13), (130, 'deski', 17)]


def totem():
    global G
    G = 'drogowskaz'
    with place((*TOTEM, H(*TOTEM))):
        with scaled(TOTEM_S):
            totem_body()


TOTEM_S = 1.0
TOTEM = (-13.0, -14.0)      # the old owl signpost, between the west road and the old trail


def owl_body():
    hull('drewno', [(x * 1.0, y * 0.95, z) for x in (-1, 1) for y in (-1, 1) for z in (0, 2.0)]
         + [(x * 0.7, y * 0.7, 2.6) for x in (-1, 1) for y in (-1, 1)])
    for s in (-1, 1):  # folded wings: carved slabs hugging the body, pointing down
        hull('drewno2', [(s * 1.0, -0.8, 0.2), (s * 1.0, 0.8, 0.2), (s * 1.0, -0.85, 2.1), (s * 1.0, 0.85, 2.1),
                         (s * 1.25, -0.6, 0.6), (s * 1.25, 0.6, 0.6), (s * 1.25, -0.7, 1.9), (s * 1.25, 0.7, 1.9)])
    hull('stare', [(x * 0.95, y * 0.95, z) for x in (-1, 1) for y in (-1, 1) for z in (2.4, 3.9)])


def owl_face():
    for s in (-1, 1):
        cyl('belki', (0.92, s * 0.45, 0), 0.4, 0.1, 8, 0.4, (0, math.pi / 2, 0))
        cyl('oczy', (1.0, s * 0.45, 0), 0.2, 0.06, 6, 0.2, (0, math.pi / 2, 0))
        hull('stare', [(-0.3, s * 0.55, 0.7), (0.3, s * 0.55, 0.7), (-0.3, s * 0.95, 0.7), (0.3, s * 0.95, 0.7),
                       (0.0, s * 0.9, 1.6)])
    hull('ochra', [(0.95, -0.18, -0.15), (0.95, 0.18, -0.15), (0.95, 0, 0.15), (1.4, 0, -0.45)])


def totem_body():
    rr = random.Random(41)
    # stone kerb of the island and its mossy earth
    n = 18
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.15, 0.15)) / n
        rock('kamien2' if i % 2 else 'kamien', (4.3 * math.cos(a), 4.3 * math.sin(a), 0.25),
             (0.85, 0.65, 0.55), 4100 + i, 9, flat=0.4)
    cyl('mech', (0, 0, 0.1), 4.1, 0.45, 18, 3.6)
    # stepped octagonal plinth
    cyl('kamien', (0, 0, 0.3), 3.0, 0.8, 8, 2.9, (0, 0, math.pi / 8))
    cyl('kamien3', (0, 0, 1.1), 2.2, 0.7, 8, 2.1, (0, 0, math.pi / 8))
    cyl('mech_k', (0, 0, 1.05), 3.0, 0.12, 8, 2.3, (0, 0, math.pi / 8))
    z0 = 1.8
    # the post: octagonal, slightly tapering, 16 studs over the plinth
    cyl('drewno', (0, 0, z0), 0.78, 6.0, 8, 0.72)
    cyl('drewno2', (0, 0, z0 + 6.0), 0.72, 7.6, 8, 0.64)
    # painted and carved bands
    for z, m in ((z0 + 0.6, 'czerwien'), (z0 + 4.9, 'ochra'), (z0 + 5.6, 'malowane'), (z0 + 12.0, 'czerwien')):
        cyl(m, (0, 0, z), 0.84, 0.35, 8, 0.84)
    for z in (z0 + 2.6, z0 + 13.0):
        cyl('belki', (0, 0, z), 0.9, 0.22, 8, 0.9)
    # carved bear face low on the post, looking down the west road
    with place((0, 0, z0 + 3.1), rz=math.radians(187)):
        hull('drewno', [(x, y, z) for x in (0.55, 1.35) for y in (-0.75, 0.75) for z in (-0.9, 0.9)])
        hull('drewno2', [(1.3, -0.4, -0.7), (1.3, 0.4, -0.7), (1.3, -0.35, 0.0), (1.3, 0.35, 0.0), (1.9, -0.25, -0.5),
                         (1.9, 0.25, -0.5), (1.9, -0.22, -0.1), (1.9, 0.22, -0.1)])
        box('belki', (1.95, 0, -0.3), (0.12, 0.3, 0.22))
        for s in (-1, 1):
            box('oczy', (1.38, s * 0.38, 0.35), (0.08, 0.22, 0.16))
            hull('drewno', [(0.9, s * 0.6, 0.8), (0.9, s * 0.95, 0.8), (1.1, s * 0.6, 0.8), (1.1, s * 0.95, 0.8),
                            (1.0, s * 0.8, 1.25)])
    # carved snake coiling round the post between the face and the arms (a band of offset blocks)
    for k in range(14):
        a = k * 0.9
        z = z0 + 6.4 + k * 0.33
        box('stare', (0.82 * math.cos(a), 0.82 * math.sin(a), z), (0.5, 0.36, 0.34), (0, 0, a))
    # the seven arms, spiralling up; each starts at the post and points one way only
    for i, (deg, paint, tilt) in enumerate(ARMS):
        z = z0 + 3.4 + i * 1.5
        L = 5.4 - (i % 3) * 0.5
        with place((0, 0, z), rz=math.radians(deg), ry=math.radians(-tilt)):
            hull(paint, [(0.55, -0.15, -0.45), (0.55, 0.15, -0.45), (0.55, -0.15, 0.45), (0.55, 0.15, 0.45),
                         (L, -0.15, -0.45), (L, 0.15, -0.45), (L, -0.15, 0.45), (L, 0.15, 0.45),
                         (L + 0.75, -0.15, 0.0), (L + 0.75, 0.15, 0.0)])
            # one carved groove along the board (no letters)
            box('ryt', ((0.9 + L) / 2, -0.17, 0.0), (L - 1.1, 0.05, 0.09), keep=(2,))
            box('belki', (0.7, 0, 0), (0.28, 0.42, 0.28))  # the peg through the post
    # the owl on top (wings folded on its body), well above the highest arm
    zt = z0 + 13.6
    with place((0, 0, zt)):
        owl_body()
    with place((0, 0, zt + 3.15), rz=math.radians(255)):  # the owl looks down the old south-west trail
        owl_face()
    # offerings on the plinth: three small lanterns standing on the step, stubs of candles
    for k, a in enumerate((40, 160, 280)):
        ar = math.radians(a)
        lantern((2.55 * math.cos(ar), 2.55 * math.sin(ar), 1.6), 0.8, light=(k != 1))
    for k in range(3):
        a = math.radians(200 + k * 17)
        cyl('grzyb2', (2.4 * math.cos(a), 2.4 * math.sin(a), 1.1), 0.12, 0.3 + 0.1 * (k % 3), 5)
        flame((2.4 * math.cos(a), 2.4 * math.sin(a), 1.4 + 0.1 * (k % 3)), 0.18)


# ---------------------------------------------------------------- v02: the Stone Guide and its watchers
def loft(rings, mat, cap0=True, cap1=True):
    """A closed skin over point loops of equal length (normals outwards; concave shapes too). `mat(centre, normal, k)`
    names the material of a face of band k."""
    b = bmesh.new()
    vs = [[b.verts.new(Vector(p)) for p in r] for r in rings]
    n = len(rings[0])
    band = {}
    for k in range(len(vs) - 1):
        for i in range(n):
            j = (i + 1) % n
            q = [vs[k][i], vs[k][j], vs[k + 1][j], vs[k + 1][i]]
            # split each quad along its shorter diagonal: crisp facets, no warped quads
            if (q[0].co - q[2].co).length <= (q[1].co - q[3].co).length:
                fs = [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
            else:
                fs = [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
            for f in fs:
                band[b.faces.new(f)] = k
    if cap0:
        band[b.faces.new(vs[0])] = -1
    if cap1:
        band[b.faces.new(vs[-1])] = len(vs) - 1
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.normal_update()
    out = {}
    for f in b.faces:
        m = mat(f.calc_center_median(), f.normal, band[f])
        t = out.setdefault(m, bmesh.new())
        t.faces.new([t.verts.new(v.co) for v in f.verts])
    b.free()
    for m, t in out.items():
        merge(t, m)


def stone_mat(seed, moss=0.62, base=('kamien', 'kamien2', 'kamien3')):
    rr = random.Random(seed)

    def pick(c, nrm, k):
        if nrm.z > moss:
            return 'mech_k'
        q = rr.random()
        return base[0] if q < 0.62 else (base[1] if q < 0.86 else base[2])
    return pick


def hood(c, s, tilt, seed, n=12, eyes=True, moss=0.62, stone=None):
    """A deep empty hood looking to local +x: a skin round its axis, a thick rim, a black hollow, two cold lights."""
    def ring(x, w, h, d, lean=0.0, dz=0.0):
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            z = (h if math.cos(t) > 0 else d) * math.cos(t)
            y = w * math.sin(t) * (1 - 0.18 * max(0.0, math.cos(t)))
            pts.append((x + lean * max(0.0, z / h), y, z + dz))
        return pts
    skin = stone or stone_mat(seed, moss)

    def mat(cc, nrm, k):
        return 'dziupla' if k >= 5 else skin(cc, nrm, k)
    with place(c, ry=tilt):
        with scaled(s):
            loft([ring(-5.0, 0.3, 0.3, 0.4, 0, -2.9), ring(-3.5, 1.5, 1.9, 1.5, 0, -0.9),ring(-1.0, 2.75, 3.8, 3.0),
                  ring(1.3, 2.95, 4.3, 3.1, 0.5), ring(2.7, 2.6, 4.2, 2.9, 1.3), ring(2.6, 2.0, 3.4, 2.5, 1.1),
                  ring(0.4, 1.5, 2.6, 2.0)], mat)
            if eyes:
                for sy in (-1, 1):
                    box('zimne', (0.62, sy * 0.62, 0.35), (0.3, 0.55, 0.3), (sy * -0.25, 0, 0), keep=(3,))


def robe(rings, n, fold, seed, moss=0.62):
    """A pleated stone robe: rings (z, rx, ry, shift x, fold depth share); every second point drawn in."""
    rr = random.Random(seed)
    j = [rr.uniform(-0.03, 0.03) for _ in range(n)]
    loops = []
    for z, rx, ry, sx, f in rings:
        loop = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1 + j[i] - (fold * f if i % 2 else 0.0)
            loop.append((sx + rx * k * math.cos(a), ry * k * math.sin(a), z))
        loops.append(loop)
    loft(loops, stone_mat(seed, moss))


GUIDE_H = 47.0
ROBE = ((-0.2, 4.75, 4.6, 0.0), (2.2, 4.45, 4.35, 0.0), (7.5, 3.75, 3.7, 0.1), (14.0, 3.15, 3.3, 0.35), (20.0, 3.0, 3.5, 0.75),
        (24.2, 2.75, 3.6, 1.15))
CAPE = ((19.4, 4.15, 5.0, 0.75), (24.4, 3.5, 4.5, 1.05), (27.6, 1.7, 2.0, 1.7))


def on_skin(rings, a, z, off=0.0):
    """The point of a figure's skin at the turn `a` and the height z, `off` outside it."""
    lo = max((r for r in rings if r[0] <= z), key=lambda r: r[0], default=rings[0])
    hi = min((r for r in rings if r[0] >= z), key=lambda r: r[0], default=rings[-1])
    t = 0.0 if hi[0] == lo[0] else (z - lo[0]) / (hi[0] - lo[0])
    rx, ry, sx = (lo[k] + (hi[k] - lo[k]) * t for k in (1, 2, 3))
    return Vector((sx + (rx + off) * math.cos(a), (ry + off) * math.sin(a), z))


def fold(m, rings, a, z0, z1, w0, w1, d0, d1, lean=0.0):
    """One heavy pleat hanging down a skin from z1 to z0: a ridge `d` proud, `w` wide."""
    pts = []
    for z, w, d, b in ((z0, w0, d0, a + lean), (z1, w1, d1, a)):
        k = w / 2 / 3.6
        pts += [on_skin(rings, b - k, z, -0.25), on_skin(rings, b + k, z, -0.25), on_skin(rings, b - k * 0.25, z, d), on_skin(rings, b + k * 0.3, z, d * 0.9)]
    hull(m, pts)


def rope(pts, r, m='lina', n=5):
    for p, q in zip(pts, pts[1:]):
        d = (Vector(q) - Vector(p)).normalized() * r * 0.4
        limb(m, Vector(p) - d, Vector(q) + d, r, r, n)


def guide_back():
    """What the west road sees: heavy pleats and moss down the robe, a pleated cape, the hood's sewn seam; and the ropes
    that carry the rack: over the shoulders, across the breast, under the arms, and one round the waist."""
    for k, (da, w, top) in enumerate(((-1.15, 1.7, 13.0), (-0.62, 2.1, 17.5), (-0.16, 1.7, 15.5), (0.33, 2.3, 17.8), (0.86, 1.8, 14.0))):
        a = math.pi + da
        m = ('kamien3', 'kamien', 'kamien2')[k % 3]
        fold(m, ROBE, a, 0.0, 6.4, w * 1.25, w * 0.85, 0.95, 0.75, 0.05 * (k - 2))
        fold(m, ROBE, a, 6.2, top, w * 0.85, w * 0.4, 0.75, 0.2)
        if k != 2:  # moss climbing the foot of a pleat, higher on the north side
            fold('mech_k', ROBE, a + 0.02, 0.1, (3.4, 6.0, 0, 4.4, 7.2)[k], w * 0.95, w * 0.25, 1.06, 0.84, 0.05 * (k - 2))
    for k, da in enumerate((-0.95, -0.5, 0.0, 0.48, 1.0)):  # the cape's pleats, longer than its hem
        a = math.pi + da
        fold(('kamien', 'kamien3')[k % 2], CAPE, a, 17.3 - 0.9 * (k % 2), 24.6, 1.9, 1.1, 0.5, 0.35)
        if k in (1, 4):
            fold('mech_k', CAPE, a, 22.2 - k * 0.4, 25.2, 1.0, 1.7, 0.56, 0.5)
    with place((2.2, 0, 30.0), ry=0.2):  # the hood's seam: a raised welt from the crown to its tail, held by a few round pegs
        with scaled(1.12):
            top = [(1.6, 0, 4.36), (-1.0, 0, 3.86), (-2.3, 0, 2.5), (-3.55, 0, 1.08), (-5.0, 0, -2.5)]
            for i in range(4):
                limb('kamien3', top[i], top[i + 1], 0.34, 0.34 if i < 3 else 0.2, 4)
                q = Vector(top[i]).lerp(Vector(top[i + 1]), 0.5)
                rock('ryt', q + Vector((0.0, 0.42, 0.0)), (0.2, 0.2, 0.2), 9280 + i, 7)
            rock('mech_k', (-2.5, -0.9, 2.0), (1.2, 0.8, 0.7), 9290, 8)
    pi = math.pi
    for s in (-1, 1):  # the carrying ropes
        rope([(-3.8, s * 2.5, 25.6), on_skin(CAPE, s * 2.25, 26.3, 0.25), on_skin(CAPE, s * 1.5, 27.0, 0.3), on_skin(CAPE, s * 0.8, 26.2, 0.3),
              on_skin(CAPE, s * 0.5, 23.6, 0.3), on_skin(CAPE, s * 0.62, 20.0, 0.35), on_skin(ROBE, s * 0.95, 17.0, 0.45),
              on_skin(ROBE, s * 1.7, 15.2, 0.4), (-3.5, s * 2.75, 14.6)], 0.27)
        for z in (14.5, 25.5):
            cyl('lina', (-3.35 - 0.04 * (z - 11.5), s * 2.5, z - 0.45), 0.46, 0.9, 6)
    rope([on_skin(ROBE, a, 13.6 - 0.9 * math.cos(a), 0.35) for a in [pi - 0.75 - (2 * pi - 1.5) * i / 11 for i in range(12)]], 0.27)
    rope([(-3.5, 2.5, 14.5), (-3.5, 0.9, 14.1), (-3.5, -0.9, 14.1), (-3.5, -2.5, 14.5)], 0.27)


def big_lantern(c, s):
    """The Guide's light: an eight-sided cage standing on the staff's head."""
    x, y, z = c
    with place(c):
        with scaled(s):
            cyl('metal', (0, 0, -0.9), 0.35, 0.9, 6, 1.25)
            cyl('metal', (0, 0, 0), 1.55, 0.3, 8, 1.45)
            cyl('zimne', (0, 0, 0.3), 0.95, 3.0, 8, 1.15)
            for i in range(8):
                a = 2 * math.pi * (i + 0.5) / 8
                p, q = (1.25 * math.cos(a), 1.25 * math.sin(a)), (1.42 * math.cos(a), 1.42 * math.sin(a))
                beam('metal', (*p, 0.2), (*q, 3.4), 0.2)
            cyl('metal', (0, 0, 3.3), 1.85, 0.3, 8, 1.75)
            cyl('metal', (0, 0, 3.6), 1.6, 1.5, 8, 0.35)
            cyl('metal', (0, 0, 5.1), 0.3, 1.0, 5, 0.0)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + 1.8 * s))), 9000, COLD))


def guide():
    """The junction's landmark: a colossal hooded wayfarer of stone on the island, its staff's cold lantern over the
    trees; it looks down the east road, on its back a peddler's rack of lanterns for the west road."""
    global G
    G = 'przewodnik'
    rr = random.Random(91)
    n = 18
    for i in range(n):  # the island's kerb and turf
        a = 2 * math.pi * (i + rr.uniform(-0.15, 0.15)) / n
        rock('kamien2' if i % 2 else 'kamien', (6.35 * math.cos(a), 6.35 * math.sin(a), 0.3), (1.2, 0.95, 0.75), 9100 + i, 9, flat=0.4)
    cyl('mech', (0, 0, 0.1), 6.1, 0.6, 18, 5.6)
    cyl('kamien2', (0, 0, 0.3), 5.7, 1.2, 8, 5.5, (0, 0, math.pi / 8))
    cyl('kamien3', (0, 0, 1.5), 5.2, 1.1, 8, 5.0, (0, 0, math.pi / 8))
    with place((0, 0, 2.4), rz=math.radians(-6)):
        robe([(-0.2, 4.75, 4.6, 0.0, 1.0), (2.2, 4.45, 4.35, 0.0, 1.0), (7.5, 3.75, 3.7, 0.1, 0.9), (14.0, 3.15, 3.3, 0.35, 0.7),
              (20.0, 3.0, 3.5, 0.75, 0.4), (24.2, 2.75, 3.6, 1.15, 0.15), (26.8, 1.7, 2.1, 1.7, 0.0)], 24, 0.17, 9200)
        # the short travelling cape over the shoulders, its hem torn
        m = 16
        top, mid, hem, ins = [], [], [], []
        for i in range(m):
            a = 2 * math.pi * i / m
            ca, sa = math.cos(a), math.sin(a)
            jag = rr.uniform(-1.3, 1.3) + (0.9 if i % 2 else -0.5) - 1.6 * (ca < -0.3)
            top.append((1.7 + 1.7 * ca, 2.0 * sa, 27.6))
            mid.append((1.05 + 3.5 * ca, 4.5 * sa, 24.4))
            hem.append((0.75 + 4.15 * ca, 5.0 * sa, 19.4 + jag))
            ins.append((0.75 + 3.2 * ca, 4.0 * sa, 19.9 + jag))
        loft([top, mid, hem, ins], stone_mat(9210, 0.5, ('kamien2', 'kamien', 'kamien3')))
        hood((2.2, 0, 30.0), 1.12, 0.2, 9220, n=14)
        # right arm: the sleeve to the staff, the hand round it
        st = Vector((4.1, -3.7, 0))
        limb('kamien', (1.3, -3.4, 23.6), (2.9, -4.9, 17.6), 1.7, 1.55, 8)
        hull('kamien', [(2.9 + 1.5 * math.cos(t), -4.7 + 0.9 * math.sin(t), 17.6 + 1.3 * math.sin(t)) for t in (0.4, 1.5, 2.6, 3.7, 4.8, 5.9)]
             + [(4.0, -4.6, 20.0), (4.0, -3.0, 20.0), (4.0, -4.9, 17.4), (4.0, -2.9, 17.4), (3.4, -4.3, 14.6), (3.4, -3.6, 14.6)])
        for k in range(4):
            box('kamien3', (st.x + 0.42, st.y, 17.9 + k * 0.62), (1.0, 1.75, 0.5), (0, 0, 0.12 * (k % 2)))
        # left arm: the sleeve forward, a cold flame over the open palm
        limb('kamien', (1.3, 3.4, 23.6), (3.0, 4.6, 17.4), 1.7, 1.5, 8)
        hull('kamien2', [(3.0 + 1.4 * math.cos(t), 4.4 + 1.2 * math.sin(t), 17.2 + 1.2 * math.cos(t)) for t in (0.4, 1.5, 2.6, 3.7, 4.8, 5.9)]
             + [(5.1, 3.9, 18.6), (5.1, 2.0, 18.6), (5.0, 3.9, 16.6), (5.0, 2.1, 16.6), (4.2, 3.6, 13.4), (4.2, 3.0, 13.4)])
        hull('kamien3', [(4.6, 1.9, 17.3), (4.6, 3.7, 17.3), (6.7, 1.9, 17.5), (6.7, 3.6, 17.5), (4.6, 1.8, 18.0), (4.6, 3.8, 18.0),
                         (6.8, 1.8, 18.1), (6.8, 3.7, 18.1)])
        for k in range(4):
            limb('kamien3', (6.5, 1.95 + k * 0.52, 17.8), (7.9 - 0.25 * abs(k - 1.5), 1.6 + k * 0.74, 18.35), 0.29, 0.24, 5)
            limb('kamien3', (7.9 - 0.25 * abs(k - 1.5), 1.6 + k * 0.74, 18.35), (8.3 - 0.3 * abs(k - 1.5), 1.5 + k * 0.8, 19.1), 0.25, 0.14, 5)
        limb('kamien3', (5.2, 3.7, 17.8), (5.7, 4.7, 18.9), 0.33, 0.2, 5)
        cyl('zimne', (5.7, 2.8, 18.1), 0.62, 0.8, 6, 0.8)
        cyl('zimne', (5.7, 2.8, 18.9), 0.8, 2.0, 6, 0.0)
        LIGHTS.append((tuple(XF @ Vector((5.9, 2.8, 20.4))), 1500, COLD))
        # the staff: a stone-grey trunk, knotted, iron-shod, the lantern on its head
        P = [st + Vector((0, 0, -0.2)), st + Vector((0.12, 0.1, 9.0)), st + Vector((0, 0, 19.0)), st + Vector((0.12, -0.1, 29.0)),
             st + Vector((0, 0, 37.2))]
        for k in range(4):
            limb('stare2' if k % 2 else 'stare', P[k], P[k + 1], 0.62 - k * 0.05, 0.57 - k * 0.05, 7)
            cyl('metal', P[k + 1] - Vector((0, 0, 0.25)), 0.72 - k * 0.04, 0.5, 7)
        big_lantern(tuple(P[4] + Vector((0, 0, 0.9))), 1.25)
        guide_back()
        # the peddler's rack on its back: two poles, two shelves of lanterns standing on them, a bedroll on top
        for sy in (-1, 1):
            beam('belki', (-3.2, sy * 2.5, 9.4), (-3.9, sy * 2.5, 26.5), 0.45)
            beam('belki', (-3.35, sy * 2.5, 9.9), (-5.9, sy * 2.5, 12.3), 0.34)  # a brace under the shelf
        for z in (12.3, 17.8):
            boxr('deski', -6.3, -3.0, -2.9, 2.9, z, z + 0.4)
            boxr('belki', -6.4, -6.1, -3.0, 3.0, z - 0.1, z + 1.0)
            for sy in (-1.6, 0.1, 1.7):
                sz = 1.6 if sy != 0.1 else 1.25
                mini_lantern((-4.9, sy, z + 0.4 + 0.57 * sz), sz)
        cyl('worek', (-4.9, -3.4, 24.0), 1.15, 6.8, 8, None, (-math.pi / 2, 0, 0))
        for sy in (-2.0, 2.0):
            cyl('belki', (-4.9, sy - 0.2, 24.0), 1.22, 0.4, 8, None, (-math.pi / 2, 0, 0))
        LIGHTS.append((tuple(XF @ Vector((-7.4, 0, 16.5))), 1500, COLD))
        # round studs along the hem, between the folds
        for i in range(0, 24, 2):
            a = 2 * math.pi * i / 24
            if math.cos(a) < -0.3:
                continue  # (the back's heavy pleats)
            with place((4.32 * math.cos(a), 4.22 * math.sin(a), 3.4 + 0.5 * (i % 4 == 0)), rz=a, ry=-0.13):
                stud('runa', (0, 0, 0), 0.24)
        # ivy up one side
        for k, (a0, da) in enumerate(((2.3, 0.10), (2.7, -0.08), (-1.5, 0.12))):
            p = None
            for t in range(6):
                z = 0.2 + t * 3.0
                r = 4.7 - 0.115 * z
                a = a0 + da * t + 0.12 * math.sin(t * 2.0 + k)
                q = Vector((r * math.cos(a), r * math.sin(a), z))
                if p:
                    limb('kora2', p, q, 0.34 - t * 0.04, 0.3 - t * 0.04, 4)
                    if t > 1:
                        rock('lisc2' if t % 2 else 'lisc4', q, (0.75, 0.75, 0.9), 9300 + k * 10 + t, 7)
                p = q
    # what travellers left at its feet, on the plaza against the kerb: bundles, small lanterns still burning
    for k, a in enumerate((25, 75, 140, 205, 265, 320)):
        ar = math.radians(a)
        x, y = 8.0 * math.cos(ar), 8.0 * math.sin(ar)
        z = surface(x, y, 0.45, ('polana', 'drogi'))
        if k % 2:
            mini_lantern((x, y, z + 0.57), 1.0)
        else:
            sack((x, y, z), 0.62, seed=9400 + k, m='worek' if k else 'beczka')


# ---------------------------------------------------------------- v02: paved roads with milestones
def flag(x, y, z, s, seed, m, thick=0.3, ry=0.8, rot=0.0):
    """A worn flagstone: an uneven many-sided plate without its underside."""
    rr = random.Random(seed)
    k = rr.choice((4, 5, 5))
    pts = []
    for i in range(k):
        a = 2 * math.pi * i / k + rr.uniform(-0.22, 0.22)
        q = s * rr.uniform(0.82, 1.08)
        lx, ly = q * math.cos(a), q * ry * math.sin(a)
        pts.append((x + lx * math.cos(rot) - ly * math.sin(rot), y + lx * math.sin(rot) + ly * math.cos(rot)))
    tilt = rr.uniform(-0.05, 0.05)
    top = [(px, py, z + tilt * (px - x)) for px, py in pts]
    poly(m, top)
    out = [(x + (px - x) * 1.07, y + (py - y) * 1.07, z - thick) for px, py in pts]
    for i in range(k):
        j = (i + 1) % k
        poly(m, [out[i], out[j], top[j], top[i]])


def paving():
    global G
    G = 'drogi'
    rr = random.Random(77)
    k = 0
    for name, hw, pts in ROADS:
        out = BEYOND[name][1]
        P = [p for p in resample(pts + BEYOND[name][0], 1.75) if 15.5 < p.length < out - 1.5]
        for i, p in enumerate(P[:-1]):
            d = (P[i + 1] - p).normalized()
            nrm = Vector((-d.y, d.x, 0))
            wear = 0.76 - 0.42 * (p.length - 15) / 50  # laid whole by the junction, broken further out
            if p.length > 60:  # ... and whole again over the joint with the game's road, then thinning out
                wear = 0.92 - 0.75 * sstep(74, out, p.length)
            rows = 4 if hw >= 5.5 else (3 if hw >= 5 else 2)
            for j in range(rows):
                if rr.random() > wear:
                    continue
                off = (-hw * 0.72 + 1.44 * hw * (j + 0.5 * (i % 2) * 0.8) / max(1, rows - 1)) + rr.uniform(-0.25, 0.25)
                if abs(off) > hw - 0.7:
                    continue
                q = p + nrm * off
                k += 1
                if i % 2 == 0:
                    flag(q.x, q.y, RH(q.x, q.y) + 0.28 + rr.uniform(0, 0.06), rr.uniform(1.25, 1.65), 9500 + k,
                         ('bruk', 'bruk2', 'kamien2')[k % 3], rot=math.atan2(d.y, d.x))


def milestones():
    """Old milestones by the roads: squat round-headed stones, leaning, a round hollow in each; some with a small
    lantern standing on top."""
    for k, (rd, dist, side, h, lamp_) in enumerate((('W', 26, 1, 2.6, 0), ('W', 37, -1, 3.0, 1), ('W', 56, 1, 2.4, 0),
                                                    ('E', 26, 1, 2.8, 1), ('E', 36, -1, 2.4, 0), ('E', 57, 1, 3.0, 1),
                                                    ('N', 29, -1, 2.6, 0), ('N', 55, 1, 2.8, 1), ('S', 36, 1, 2.6, 0),
                                                    ('S', 45, -1, 2.8, 1))):
        name, hw, pts = [r for r in ROADS if r[0] == rd][0]
        P = resample(pts, 1.0)
        i = min(range(len(P) - 1), key=lambda q: abs(P[q].length - dist))
        d = (P[i + 1] - P[i]).normalized()
        nrm = Vector((-d.y, d.x, 0)) * side
        c = P[i] + nrm * (hw + 1.3)
        rr = random.Random(9700 + k)
        with place((c.x, c.y, H(c.x, c.y)), rz=face_rz(-nrm.x, -nrm.y), rx=rr.uniform(-0.12, 0.05), ry=rr.uniform(-0.12, 0.12)):
            prof = [(-0.85, -0.7), (0.85, -0.7), (0.8, h - 0.7), (0.5, h - 0.15), (0, h), (-0.5, h - 0.15), (-0.8, h - 0.7)]
            hull('kamien3' if k % 2 else 'kamien', [(px, sy * 0.42, pz) for px, pz in prof for sy in (-1, 1)])
            stud('ryt', (0.0, -0.42, h * 0.6), 0.24, 0.05, 8, (0, 0, -math.pi / 2))
            if lamp_:
                box('metal', (0, 0, h + 0.02), (0.9, 0.7, 0.16))
                mini_lantern((0, 0, h + 0.62), 0.9)


# ---------------------------------------------------------------- v02: the cult's yard behind the stone ring
YARD = (108.0, 34.0)
ELITE = (80.0, 76.0)
PLAZA_R, ELITE_R = 27.0, 20.2    # the paved floors (their kerbs outside)
SEAT = (90.2, 98.8)         # the elder's throne, behind the Elite on the level ground short of the stream's bank
# the watchers round the plaza's far side and the Elite's circle: x, y, height, who, what it looks at.
# who: 0 whole, 1 its lantern gone out, 2 headless, 3 kneeling, 4 broken in two, 5 holding its lantern up, 6 with a staff
WATCHERS = [
    (95.5, 3.6, 14.5, 6, 'road'), (133.0, 5.6, 11.5, 5, 'road'),                                      # either side of the way in
    (138.5, 21.0, 9.0, 0, YARD), (133.6, 53.0, 13.0, 1, SEAT), (124.4, 60.4, 14.0, 4, SEAT), (113.2, 65.6, 13.0, 3, SEAT),  # the far side
    (105.0, 82.0, 10.0, 0, SEAT), (102.0, 94.0, 8.5, 2, SEAT), (77.6, 100.6, 13.0, 0, SEAT), (63.6, 93.8, 15.5, 5, ELITE),
    (55.8, 81.0, 9.0, 3, SEAT), (57.0, 67.6, 11.5, 1, ELITE),
]
HEAP = (140.6, 37.0)        # the stolen lanterns, at the plaza's far end
_T = json.load(open(os.path.join(HERE, 'teren_podworza.json')))


def T(x, y):
    """The game's ground by the yard over the model's base (teren_podworza.json: tools/world_audit's dump, 2 studs apart)."""
    rows, st = _T['rows'], _T['step']
    u = min(max((x - _T['x0']) / st, 0), len(rows[0]) - 1.001)
    v = min(max((y - _T['y0']) / st, 0), len(rows) - 1.001)
    i, k = int(u), int(v)
    fu, fv = u - i, v - k
    return ((rows[k][i] * (1 - fu) + rows[k][i + 1] * fu) * (1 - fv) + (rows[k + 1][i] * (1 - fu) + rows[k + 1][i + 1] * fu) * fv)


def watcher(c, h, rz, seed, who=0):
    """A lesser hooded figure, `h` studs tall when it stands whole, its lantern in its hands (`who`: WATCHERS)."""
    rr = random.Random(seed)
    s = h / 10.0
    with place(c, rz=rz, rx=rr.uniform(-0.05, 0.05), ry=rr.uniform(-0.03, 0.06)):
        with scaled(s):
            hull('kamien2', [(1.95 * math.cos(2 * math.pi * i / 8 + 0.4), 1.95 * math.sin(2 * math.pi * i / 8 + 0.4), z)
                             for i in range(8) for z in (-1.2, 0.35)])
            if who == 3:  # on its knees, its lantern set down before it
                robe([(0.3, 2.3, 1.75, -0.6, 1.0), (1.7, 1.75, 1.5, -0.35, 0.8), (4.0, 1.1, 1.4, 0.45, 0.4), (5.3, 0.6, 0.8, 1.0, 0.0)],
                     10, 0.2, seed, 0.7)
                hood((1.35, 0, 5.85), 0.42, 0.62, seed + 1, n=8, moss=0.7)
                for sy in (-1, 1):
                    hull('kamien', [(0.7, sy * 1.45, 4.7), (1.3, sy * 1.0, 4.7), (0.6, sy * 1.45, 3.4), (1.2, sy * 1.6, 3.0),
                                    (2.7, sy * 0.35, 2.2), (2.7, sy * 0.9, 2.1), (2.4, sy * 0.4, 1.0), (2.4, sy * 0.85, 1.0)])
                boxr('kamien3', 2.0, 3.9, -0.8, 0.8, -1.0, 0.5)
                mini_lantern((3.0, 0, 1.25), 1.2)
                return
            if who == 4:  # snapped at the waist: the stump, and the upper half on its back beside it
                loops = []
                for z, rx, ry, sx, f in ((0.3, 1.6, 1.6, 0.0, 1.0), (2.6, 1.25, 1.35, 0.05, 0.9), (4.3, 1.1, 1.35, 0.15, 0.6)):
                    loops.append([(sx + rx * (1 - 0.2 * f * (i % 2)) * math.cos(math.pi * i / 5), ry * (1 - 0.2 * f * (i % 2)) * math.sin(math.pi * i / 5),
                                   z + (rr.uniform(-0.9, 1.0) if z > 4 else 0)) for i in range(10)])
                loops.append([(0.15 + (x - 0.15) * 0.35, y * 0.35, 3.7) for x, y, _ in loops[-1]])
                loft(loops, stone_mat(seed, 0.7))
                with place((0.9, -2.0, 1.05), rz=2.3, ry=-1.45):
                    robe([(0.0, 1.0, 1.35, 0.0, 0.8), (2.0, 1.05, 1.4, 0.2, 0.5), (3.4, 0.6, 0.8, 0.45, 0.0)], 8, 0.2, seed, 2.0)
                    hood((0.55, 0, 4.15), 0.42, 0.24, seed + 1, n=8, moss=2.0, eyes=False)
                rock('kamien', (1.2, 2.2, 0.0), (0.7, 0.55, 0.5), seed + 5, 8)
                p = XF @ Vector((3.0, 0.7, 0))  # (its dead lantern, on the ground or the kerb before it)
                q = XF.inverted() @ Vector((p.x, p.y, surface(p.x, p.y, 0.5 * s, ('podworze', 'straznicy'), p.z + 3)))
                mini_lantern((q.x, q.y, q.z + 0.57 * 1.05), 1.05, glass='ryt')
                return
            robe([(0.3, 1.6, 1.6, 0.0, 1.0), (3.0, 1.2, 1.3, 0.05, 0.9), (6.2, 1.05, 1.4, 0.3, 0.5), (7.6, 0.6, 0.8, 0.55, 0.0)],
                 10, 0.2, seed, 0.7)
            if who != 2:
                hood((0.65, 0, 8.35), 0.42, 0.24 if who < 5 else 0.05, seed + 1, n=8, moss=0.7, eyes=(who != 1))
            else:
                hood((2.6, 1.9, 0.75), 0.42, 0.9, seed + 1, n=8, eyes=False)
            if who == 5:  # one arm up with the light, the other at its breast
                limb('kamien', (0.45, -1.15, 6.5), (2.1, -2.0, 8.5), 0.62, 0.5, 6)
                box('kamien3', (2.35, -2.05, 8.75), (0.95, 0.95, 0.35))
                mini_lantern((2.35, -2.05, 9.6), 1.25)
                limb('kamien', (0.5, 1.2, 6.5), (1.7, 0.4, 5.3), 0.6, 0.45, 6)
                return
            if who == 6:  # the Guide's lesser brother: a staff with a lantern on its head
                limb('stare2', (2.0, -1.55, -0.4), (1.85, -1.6, 10.4), 0.22, 0.18, 6)
                cyl('metal', (1.85, -1.6, 10.3), 0.3, 0.2, 6, 0.5)
                mini_lantern((1.85, -1.6, 11.25), 1.35)
                limb('kamien', (0.45, -1.15, 6.6), (1.75, -1.55, 6.1), 0.62, 0.55, 6)
                limb('kamien', (0.5, 1.2, 6.5), (1.7, 0.4, 5.3), 0.6, 0.45, 6)
                return
            for sy in (-1, 1):  # the sleeves meeting under the lantern
                hull('kamien', [(0.4, sy * 1.45, 6.9), (0.9, sy * 1.0, 6.9), (0.2, sy * 1.4, 5.4), (0.9, sy * 1.55, 5.0),
                                (2.1, sy * 0.1, 5.5), (2.1, sy * 0.75, 5.4), (1.9, sy * 0.15, 4.0), (1.9, sy * 0.6, 4.0)])
            box('kamien3', (2.25, 0, 5.5), (0.9, 1.2, 0.3))
            if who == 0:
                mini_lantern((2.3, 0, 6.25), 1.05)
            elif who == 1:
                mini_lantern((2.3, 0, 6.25), 1.05, glass='ryt')


def facing(x, y, look):
    """The turn (radians) of a watcher at (x, y) towards what it looks at."""
    tx, ty = (114.0, -12.0) if look == 'road' else look
    return math.atan2(ty - y, tx - x)


PITCH, COURSE, CORE = 8.4, 2.8, 3.3     # the floors' spiral: three courses wound together, one of them the cult's road


def moss_hole(quad, seed):
    """Where a slab is gone: a low cushion of moss, its ragged edge creeping over the neighbours here and falling short
    of them there (its rim runs under the slabs' tops, so no straight side is left), some with a tuft or two of grass."""
    rr = random.Random(seed)
    c = sum((Vector(p) for p in quad), Vector()) / 4
    u, v = (Vector(quad[1]) + Vector(quad[2])) / 2 - c, c - (Vector(quad[2]) + Vector(quad[3])) / 2  # (v inwards: the ring runs counter-clockwise)
    u.z = v.z = 0
    n = 10
    m = c + u * rr.uniform(-0.25, 0.25) + v * rr.uniform(-0.25, 0.25)
    top = (m.x, m.y, T(m.x, m.y) + 0.55)
    ring = []
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.3, 0.3)) / n
        k = rr.uniform(2.0, 2.8) if i % 2 else rr.uniform(1.3, 1.8)
        p = c + u * k * math.cos(a) + v * k * math.sin(a)
        ring.append((p.x, p.y, T(p.x, p.y) + 0.2))
    for i in range(n):
        poly('mech', [top, ring[i], ring[(i + 1) % n]])
    for t in range(rr.choice((1, 2, 2))):
        a = rr.uniform(0, 2 * math.pi)
        g = c + u * 0.55 * math.cos(a) + v * 0.55 * math.sin(a)
        tuft(g.x, g.y, rr)


def tuft(x, y, rr):
    """Four blades of grass in the moss of the yard's floor."""
    g = Vector((x, y, T(x, y) + 0.3))
    for b_ in range(4):
        a = 2 * math.pi * (b_ + rr.uniform(-0.3, 0.3)) / 4
        d, L = Vector((math.cos(a), math.sin(a), 0)), rr.uniform(0.55, 0.95)
        w = Vector((-d.y, d.x, 0)) * 0.13
        tip = g + d * 0.4 * L + Vector((0, 0, L))
        f0, f1, f2 = g + d * 0.02 + w, g + d * 0.02 - w, g + d * 0.22
        for f in ((f0, f1, tip), (f1, f2, tip), (f2, f0, tip)):
            poly('trawa', f)


def spiral_floor(cx, cy, R, end, seed, bright=False):
    """A sunken floor of worn slabs laid along a spiral: one dark course of the three is a road that only winds inwards, a
    groove along it from the rim (at the turn `end`) to a plain worn stone in the middle. The line in the groove is old: dim,
    of uneven width, dead or overgrown for about a third of its way; only the `bright` floor's last turn still shines.
    Round it a broken kerb. All of it within half a stud: a floor to fight on."""
    q = random.Random(seed)
    wmax = (R - 1.2 - COURSE / 2 - CORE) / PITCH * 2 * math.pi   # how far the cold line winds
    a0 = end - wmax

    def at(r, a, up):
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        return (x, y, T(x, y) + up)
    # the bed the slabs lie in
    rad = [r for r in (R * 0.34, R * 0.67, R * 0.87) ] + [R + 0.7]
    n = 24
    prev = None
    for r in rad:
        loop = [at(r, 2 * math.pi * i / n, 0.17) for i in range(n)]
        if prev is None:
            for i in range(n):
                poly('ziemia', [at(0, 0, 0.17), loop[i], loop[(i + 1) % n]])
        else:
            strip('ziemia', loop, prev)
        prev = loop
    # the slabs
    tone = {0: ('kamien2',), 1: ('bruk', 'bruk2', 'kamien3'), 2: ('bruk2', 'bruk', 'kamien')}
    count = 0
    for c in range(3):
        th = -2 * math.pi
        while True:
            r_in = CORE + PITCH * th / (2 * math.pi) + c * COURSE
            if r_in > R - 0.5:
                break
            r_mid = max(r_in + COURSE / 2, 1.0)
            dth = q.uniform(3.1, 4.3) / r_mid if c else 3.3 / r_mid
            dth = min(dth, 0.9)
            nx = th + dth
            r2 = CORE + PITCH * nx / (2 * math.pi) + c * COURSE
            g = 0.09
            A, B = th + g / r_mid, nx - g / r_mid
            j = (lambda: q.uniform(-0.1, 0.1)) if c else (lambda: 0.0)
            quad = [(r_in + g, A), (r2 + g, B), (r2 + COURSE - g, B), (r_in + COURSE - g, A)]
            th = nx
            quad = [(min(max(r + j(), CORE), R), a) for r, a in quad]
            if (quad[3][0] - quad[0][0]) + (quad[2][0] - quad[1][0]) < 0.9:
                continue
            count += 1
            roll = q.random()
            if c and roll < 0.05:  # a slab gone: moss in its bed
                if roll < 0.03:
                    moss_hole([at(r, a0 + a, 0) for r, a in quad], seed * 1000 + count)
                continue
            m = tone[c][int(q.random() * len(tone[c]))]
            up = [0.31] * 4
            if c and roll < 0.24:  # one heaved out of its bed by a root or a foot
                k = int(q.random() * 4)
                up = [0.27 + 0.13 * (i in (k, (k + 1) % 4)) for i in range(4)]
            elif c:
                up = [0.31 + q.uniform(-0.02, 0.03)] * 4

            def slab(qd, up, sides):
                top = [at(r, a0 + a, u) for (r, a), u in zip(qd, up)][::-1]  # (counter-clockwise: its face up)
                poly(m, top)
                if sides:
                    low = [(x, y, z - 0.2) for x, y, z in top]
                    for i in range(4):
                        k2 = (i + 1) % 4
                        poly(m, [low[i], low[k2], top[k2], top[i]])
            if c and 0.24 < roll < 0.36:  # one cracked across
                t = q.uniform(0.35, 0.65)
                u = t + q.uniform(-0.12, 0.12)
                mix = (lambda p_, q_, w: (p_[0] + (q_[0] - p_[0]) * w, p_[1] + (q_[1] - p_[1]) * w))
                slab([quad[0], mix(quad[0], quad[1], t - 0.025), mix(quad[3], quad[2], u - 0.025), quad[3]], up, True)
                slab([mix(quad[0], quad[1], t + 0.025), quad[1], quad[2], mix(quad[3], quad[2], u + 0.025)], [v - 0.05 for v in up], False)
            else:
                slab(quad, up, roll < 0.24)
    # the core: one round slab
    core = [at(CORE - 0.12, 2 * math.pi * (i + 0.5) / 9, 0.33) for i in range(9)]
    poly('kamien2', core)
    # the cold line: a dark groove with the light in it, wound along the dark course

    def line(P, w, m, up):
        L, Rr = [], []
        for i, p_ in enumerate(P):
            d = (Vector(P[min(i + 1, len(P) - 1)]) - Vector(P[max(i - 1, 0)])).normalized() * (w[i] if isinstance(w, list) else w) / 2
            L.append((p_[0] - d.y, p_[1] + d.x, T(p_[0], p_[1]) + up))
            Rr.append((p_[0] + d.y, p_[1] - d.x, T(p_[0], p_[1]) + up))
        strip(m, Rr, L, closed=False)
    P = []
    th = 0.0
    while th < wmax:
        r = CORE + PITCH * th / (2 * math.pi) + COURSE / 2
        P.append(at(r, a0 + th, 0)[:2])
        th += 2.3 / r
    # ... and off it in one bend to the middle of the threshold, where the other floor's line comes to meet it
    P = P[:-3]
    p0, t0 = Vector(P[-1]), (Vector(P[-1]) - Vector(P[-2])).normalized()
    p3, t3 = Vector(THRESHOLD), Vector((math.cos(end + 0.75), math.sin(end + 0.75)))
    b = (p3 - p0).length * 0.42
    for i in range(1, 8):
        t = i / 7
        P.append(tuple(p0 * (1 - t) ** 3 + (p0 + t0 * b) * 3 * t * (1 - t) ** 2 + (p3 - t3 * b) * 3 * t * t * (1 - t) + p3 * t ** 3))
    line(P, 0.9, 'ryt', 0.335)
    # the worn stone in the middle: trodden round, nothing cut in it
    k = 11
    edge = [(q.uniform(1.75, 2.3), 2 * math.pi * (i + q.uniform(-0.25, 0.25)) / k) for i in range(k)]
    hull('kamien3' if bright else 'kamien', [at(r, a, 0.3) for r, a in edge] + [at(r * 0.72, a, 0.46) for r, a in edge])
    # the light left in the groove, `s` studs along it from the middle
    S = [0.0]
    for a, b in zip(P, P[1:]):
        S.append(S[-1] + math.dist(a, b))
    total = S[-1]
    turn = 0.0      # where the last whole turn begins
    if bright:
        turn = S[next(i for i, p_ in enumerate(P) if math.dist(p_, (cx, cy)) > CORE + PITCH + COURSE / 2)]

    def on(s):
        i = min(max(next((i for i, v in enumerate(S) if v >= s), len(S) - 1), 1), len(S) - 1)
        t = (s - S[i - 1]) / (S[i] - S[i - 1])
        return tuple(Vector(P[i - 1]).lerp(Vector(P[i]), min(max(t, 0), 1)))

    def span(s0, s1):
        return [s0] + [v for v in S if s0 + 0.3 < v < s1 - 0.3] + [s1]
    if bright:
        ss = span(0.5, turn)
        line([on(v) for v in ss], [0.22] + [0.44 + 0.05 * math.sin(v * 1.3) for v in ss[1:-1]] + [0.3], 'runa', 0.375)
    s, dead, kind = turn + 0.9, 0.0, 0
    lit = 0.0
    if not bright:
        s += 1.5
    while s < total - 0.05:
        e = min(s + q.uniform(5.5, 13.0), total)
        if total - e < 3.0:
            e = total
        ss = span(s, e)
        w0 = q.uniform(0.24, 0.42)
        line([on(v) for v in ss], [0.1 if v < total - 0.05 and v in (s, e) else w0 * q.uniform(0.7, 1.25) for v in ss], 'linia', 0.375)
        lit += e - s
        s = e
        if s >= total:
            break
        g = q.uniform(3.2, 6.8)
        dead += g
        kind += 1
        if kind % 2 == 0:       # turf crept over it, ragged
            m = max(3, int(g / 1.1))
            A, B, C = [], [], []    # its two ragged rims run under the slabs' tops, the crest between them over the line
            mr = random.Random(seed * 77 + kind)
            for i in range(m + 1):
                u = s + g * i / m
                c0, c1 = Vector(on(u - 0.05)), Vector(on(u + 0.05))
                d = (c1 - c0).normalized()
                w = 0.5 if i in (0, m) else 1.0
                o = mr.uniform(-0.25, 0.25) * w
                C.append((c0.x - d.y * o, c0.y + d.x * o, T(c0.x, c0.y) + (0.36 if i in (0, m) else mr.uniform(0.46, 0.56))))
                for side, L in ((1, A), (-1, B)):
                    q.random()
                    o = (mr.uniform(1.6, 2.4) if (i + (side > 0)) % 2 else mr.uniform(1.0, 1.7)) * w * side
                    x, y = c0.x - d.y * o, c0.y + d.x * o
                    L.append((x, y, T(x, y) + 0.2))
            strip('mech', C, A, closed=False)
            strip('mech', B, C, closed=False)
            if mr.random() < 0.6:
                tuft(*(Vector(C[m // 2]) + Vector((mr.uniform(-0.4, 0.4), mr.uniform(-0.4, 0.4), 0))).xy, mr)
        s += g
    print('  line: bright %.0f, dim %.0f, dead or overgrown %.0f studs (%.0f%%)' % (turn, lit, total - turn - lit, 100 * (total - turn - lit) / total))
    # the kerb: broken stones sunk round it, open where the ways come in
    n = int(2 * math.pi * (R + 0.65) / 3.0)
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = cx + (R + 0.7) * math.cos(a), cy + (R + 0.7) * math.sin(a)
        roll = q.random()
        if roll < 0.1 or any(math.hypot(x - wx, y - wy) < wr for wx, wy, wr in YARD_WAYS):
            continue
        L = 1.36 if roll > 0.3 else q.uniform(0.7, 1.05)
        top = q.uniform(0.36, 0.5) if roll > 0.25 else q.uniform(0.2, 0.32)
        with place((x, y, T(x, y)), rz=a + math.pi / 2 + q.uniform(-0.06, 0.06), rx=q.uniform(-0.05, 0.05), ry=q.uniform(-0.05, 0.05)):
            hull(('kamien', 'kamien3', 'kamien2')[i % 3], [(sx * L, sy * 0.62, -0.5) for sx in (-1, 1) for sy in (-1, 1)]
                 + [(sx * (L - q.uniform(0.02, 0.25)), sy * q.uniform(0.44, 0.56), top) for sx in (-1, 1) for sy in (-1, 1)])
    return count


# the middle of the gap between the two floors
THRESHOLD = tuple(Vector(YARD).lerp(Vector(ELITE), (PLAZA_R + (math.dist(YARD, ELITE) - PLAZA_R - ELITE_R) / 2) / math.dist(YARD, ELITE)))
# where a way crosses a kerb: from the east road, between the two floors, down from the stone ring
YARD_WAYS = ((112.7, 6.6, 4.2), (93.3, 56.6, 4.6), (90.9, 58.9, 4.6), (80.6, 37.6, 3.2))


def yard():
    global G, XF
    rr = random.Random(97)
    # the ground: two sunken floors, their cold lines one road through the threshold between them
    G = 'podworze'
    link = math.atan2(ELITE[1] - YARD[1], ELITE[0] - YARD[0])
    spiral_floor(*YARD, PLAZA_R, link, 3)
    spiral_floor(*ELITE, ELITE_R, link + math.pi, 5, bright=True)
    d = Vector((math.cos(link), math.sin(link)))
    nrm = Vector((-d.y, d.x))
    k = 0
    for t in (1.0, 2.4):  # the threshold's slabs
        for sg in (-1, 1):
            c = Vector(YARD) + d * (PLAZA_R + t) + nrm * sg * 2.0
            k += 1
            flag(c.x, c.y, T(c.x, c.y) + 0.28, 0.98, 10050 + k, ('bruk', 'bruk2')[k % 2], rot=link + math.pi / 2, ry=0.66)
    for t in (0.9, 2.3):
        c = Vector(YARD) + d * (PLAZA_R + t)
        poly('kamien2', [(*(c + d * a_ + nrm * b_), T(*(c + d * a_ + nrm * b_)) + 0.31) for a_, b_ in ((-0.66, -0.95), (0.66, -0.95), (0.66, 0.95), (-0.66, 0.95))])
    # the ways: from the east road through the gate, from the stone ring's bank to the yard
    for a, b_, w in (((112.5, -17.0), (112.8, 6.0), 3.0), ((62.5, 40.0), (80.0, 37.7), 2.4)):
        a, b_ = Vector((*a, 0)), Vector((*b_, 0))
        d = (b_ - a).normalized()
        nrm = Vector((-d.y, d.x, 0))
        m = int((b_ - a).length / 2.7)
        for i in range(m + 1):
            for sgn in (-1, 1):
                if rr.random() > 0.82:
                    continue
                p = a.lerp(b_, i / max(1, m)) + nrm * (sgn * w * 0.5 + rr.uniform(-0.3, 0.3)) + d * (0.7 * sgn)
                k += 1
                flag(p.x, p.y, T(p.x, p.y) + 0.26, rr.uniform(1.15, 1.4), 10100 + k, ('bruk', 'bruk2', 'kamien2')[k % 3], rot=math.atan2(d.y, d.x))
    # the watchers: the two at the way in look out at who comes, most of the others to the throne
    G = 'straznicy'
    for i, (x, y, h, who, look) in enumerate(WATCHERS):
        rz = facing(x, y, look)
        watcher((x, y, T(x, y) - 0.1), h, rz, 9600 + i * 3, who)
        if i in (0, 1, 9):
            LIGHTS.append(((x + 0.5 * h * math.cos(rz), y + 0.5 * h * math.sin(rz), T(x, y) + h * 0.8), 500, COLD))
    # the heap of stolen lanterns: milestones pulled out of the roads and stacked, the lanterns standing on them
    G = 'stos'
    hx, hy = HEAP
    z0 = T(hx, hy)
    with place((hx, hy, z0), rz=math.atan2(YARD[1] - hy, YARD[0] - hx)):
        lv = 0.0
        for lvl, (rad, cnt, th) in enumerate(((4.6, 9, 1.5), (3.5, 7, 1.5), (2.4, 5, 1.6), (1.3, 3, 1.7))):
            cyl('kamien2', (0, 0, lv - (1.2 if lvl == 0 else 0)), rad * 0.92, th + (1.2 if lvl == 0 else 0), 8, rad * 0.84, (0, 0, lvl * 0.3))
            for i in range(cnt):
                a = 2 * math.pi * (i + 0.5 * (lvl % 2)) / cnt
                with place((rad * 0.86 * math.cos(a), rad * 0.86 * math.sin(a), lv), rz=a + rr.uniform(-0.25, 0.25), ry=rr.uniform(-0.12, 0.05)):
                    L = 2 * math.pi * rad / cnt * 0.47
                    hull(('kamien', 'kamien3', 'kamien2')[(i + lvl) % 3],
                         [(px, sy * L * q, pz) for sy in (-1, 1) for px, q, pz in ((-0.7, 1, -0.4), (0.85, 1, -0.4), (0.75, 1, th - 0.45),
                                                                                    (0.5, 0.8, th), (-0.7, 0.8, th))])
                    if (i + lvl) % 3 == 0:
                        stud('ryt', (0.82, 0, th * 0.5), 0.24, 0.05, 8, (0, -0.1, 0))
                    if (i * 2 + lvl) % 3 != 1:
                        sz = rr.uniform(0.95, 1.35)
                        mini_lantern((0.15, rr.uniform(-0.3, 0.3), th + 0.57 * sz), sz)
            lv += th
        mini_lantern((0, 0, lv + 1.45), 2.6)
    # ... and four set down before it, each on what lies under it: the slabs' tops, or the grass beyond the kerb
    u = math.atan2(YARD[1] - hy, YARD[0] - hx)
    for k2, (dx, dy, sz, tip) in enumerate(((6.35, 2.6, 1.0, 0), (6.55, -1.2, 1.25, 0), (6.6, -4.2, 0.9, 1), (3.4, 5.2, 1.1, 0))):
        wx, wy = hx + dx * math.cos(u) - dy * math.sin(u), hy + dx * math.sin(u) + dy * math.cos(u)
        with place((wx, wy, surface(wx, wy, 0.5 * sz) + (0.43 if tip else 0.57) * sz), rz=u + k2, ry=(math.pi / 2 if tip else 0)):
            mini_lantern((0, 0, 0), sz)
            if tip:
                box('metal', (0, 0, -0.5 * sz), (0.86 * sz, 0.86 * sz, 0.16 * sz), keep=(0,))  # (its underside shows)
    LIGHTS.append(((hx - 5.5, hy, z0 + 6.0), 2500, COLD))
    throne()


def throne():
    """The elder's throne behind the Elite: two low steps, a seat of road stones, its back a stone robe rising into the
    Guide's own hood over whoever sits there, the Guide's lantern for a crown, two lantern piers beside it."""
    global G
    G = 'stos'
    x, y = SEAT
    with place((x, y, T(x, y)), rz=math.atan2(ELITE[1] - y, ELITE[0] - x)):
        for m, x0, x1, w, z0, z1 in (('kamien2', -4.6, 4.3, 6.4, -2.0, 0.55), ('kamien', -4.2, 2.9, 5.2, 0.4, 1.15)):
            hull(m, [(px, sy * py, z) for sy in (-1, 1) for z in (z0, z1) for px, py in ((x0, w * 0.8), (x0 + 1.4, w), (x1 - 1.8, w), (x1, w * 0.62))])
        boxr('kamien3', -2.6, 1.7, -2.3, 2.3, 1.1, 4.1)
        boxr('kamien2', -2.6, 2.05, -2.45, 2.45, 4.05, 4.5)
        for sy in (-1, 1):
            hull('kamien', [(px, sy * py, pz) for px, pz in ((-2.6, 1.0), (2.3, 1.0), (-2.6, 7.4), (2.0, 6.4)) for py in (2.35, 3.5)])
            hull('kamien3', [(px, sy * py, pz) for px, pz in ((-2.6, 7.35), (2.5, 6.25), (-2.6, 7.9), (2.5, 6.85)) for py in (2.2, 3.7)])
            mini_lantern((1.5, sy * 2.95, 7.75), 1.15)
        robe([(0.8, 1.9, 4.5, -3.0, 1.0), (6.0, 1.7, 4.0, -3.05, 0.9), (12.0, 1.5, 3.6, -3.0, 0.7), (15.6, 1.35, 3.3, -2.9, 0.35),
              (18.0, 0.9, 1.8, -2.6, 0.0)], 18, 0.2, 9930, 0.55)
        hood((-2.0, 0, 20.0), 0.86, 0.26, 9940, n=12)
        # the plate behind the sitter's head: the same road winding to the same lantern
        hull('kamien3', [(px, sy * w, z) for px, k in ((-1.6, 1.0), (-1.12, 0.93)) for sy in (-1, 1) for w, z in ((2.0 * k, 4.4), (2.0 * k, 12.4), (1.1 * k, 14.0))])
        # (a line that only winds outwards round a worn boss, like the floor's; no stem: that made a crozier of it)
        m = 25
        A, B = [], []
        for i in range(m + 1):
            t = math.tau * (0.1 + 2.15 * i / m)
            r, w = 0.42 + 0.083 * t, 0.13 * min(1.0, 0.3 + 0.35 * min(i, m - i))
            A.append((-1.05, (r + w) * math.cos(t), 9.6 + (r + w) * math.sin(t)))
            B.append((-1.05, (r - w) * math.cos(t), 9.6 + (r - w) * math.sin(t)))
        strip('runa', B, A, closed=False)
        stud('kamien', (-1.12, 0, 9.6), 0.3, 0.1, 7)
        # the piers: one whole with its lantern, one broken off lower
        for sy, h, lit in ((-1, 13.2, True), (1, 9.4, False)):
            hull('kamien2' if lit else 'kamien', [(-3.2 + dx * k, sy * (5.1 + dy * k), z) for dx in (-0.95, 0.95) for dy in (-0.85, 0.85)
                                                  for z, k in ((-1.0, 1.15), (h - (0 if lit else 1.4 * (dx > 0)), 0.8))])
            if lit:
                hull('kamien3', [(-3.2 + dx, sy * 5.1 + dy, h + dz) for dx in (-1.05, 1.05) for dy in (-1.05, 1.05) for dz in (-0.1, 0.45)])
                mini_lantern((-3.2, sy * 5.1, h + 0.45 + 0.58 * 1.7), 1.7)
        rock('kamien', (-1.6, 7.4, 0.2), (1.1, 0.9, 0.9), 9950, 9, flat=0.4)
        cyl('kamien2', (-1.95, 0, 22.4), 1.5, 1.35, 8, 1.25)
        big_lantern((-1.95, 0, 24.3), 0.8)
        LIGHTS[-1] = (LIGHTS[-1][0], 3000, COLD)
        LIGHTS.append((tuple(XF @ Vector((3.2, 0, 9.0))), 900, COLD))


# ---------------------------------------------------------------- v02: what is left of a caravan
CARAVAN = (77.0, 3.0)


def wheel(c, r, rot):
    M = mtx(c, rot)
    n = 9
    for i in range(n):
        a, b_ = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        hull('belki', [(q * math.cos(t), q * math.sin(t), z) for t in (a, b_) for q in (r, r * 0.84) for z in (-0.17, 0.17)], M)
    for i in range(5):  # an odd count of spokes
        a = 2 * math.pi * i / 5
        with_m = M @ Matrix.Rotation(a, 4, 'Z')
        hull('stare2', [(x, y, z) for x in (0.1, r * 0.88) for y in (-0.12, 0.12) for z in (-0.1, 0.1)], with_m)
    hull('metal', [(0.38 * math.cos(2 * math.pi * i / 6), 0.38 * math.sin(2 * math.pi * i / 6), z) for i in range(6) for z in (-0.3, 0.3)], M)


def trunk(c, rz, s=1.0, open_=False, m='czerwien'):
    with prop('trunk', 0.0, 1.3 * s, 0.8 * s, c, (0, 0, rz)):
        with place(c, rz=rz):
            with scaled(s):
                boxr(m, -1.3, 1.3, -0.8, 0.8, 0, 1.2)
                for x in (-0.8, 0.8):
                    boxr('belki', x - 0.13, x + 0.13, -0.86, 0.86, 0, 1.26)
                if open_:
                    with place((0, 0.8, 1.2), rx=-1.9 + math.pi):
                        boxr(m, -1.3, 1.3, -0.05, 1.5, -0.35, 0)
                    boxr('worek', -1.1, 1.1, -0.6, 0.6, 1.2, 1.4)
                else:
                    hull(m, [(x, y, z) for x in (-1.3, 1.3) for y, z in ((-0.8, 1.24), (0.8, 1.24), (-0.5, 1.65), (0.5, 1.65))])


def caravan():
    """A covered wagon run off the road, down on its broken axle, grown over; its people's things in the grass."""
    global G
    G = 'wrak'
    cx, cy = CARAVAN
    z0 = T(cx, cy)
    with place((cx, cy, z0 + 0.55), rz=2.75, rx=-0.24, ry=0.05):
        boxr('deski', -4.4, 4.4, -1.9, 1.9, 1.3, 1.65)
        for sy in (-1, 1):
            for i in range(2):
                boxr('stare' if i else 'stare2', -4.4, 4.4 - 1.5 * (i and sy > 0), sy * 1.9 - 0.14, sy * 1.9 + 0.14, 1.65 + i * 0.95, 2.52 + i * 0.95)
            for x in (-4.0, -1.3, 1.3, 4.0):
                boxr('belki', x - 0.17, x + 0.17, sy * 2.1 - 0.12, sy * 2.1 + 0.12, 1.2, 3.7)
        boxr('stare', -4.5, -4.2, -1.9, 1.9, 1.65, 3.3)
        for x in (-2.8, 2.8):
            boxr('belki', x - 0.25, x + 0.25, -2.5, 2.5, 0.95, 1.3)
        # hoops and the torn cover: two bays kept, one bay a rag on one side
        def arc(x, r=2.15, n=6, drop=0.0):
            return [(x, -r * math.cos(math.pi * i / n), 3.55 + (r + 0.75 - drop) * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for x in (-4.0, -1.3, 1.3, 4.0):
            A = arc(x)
            for i in range(6):
                beam('belki', A[i], A[i + 1], 0.2)
        for x0, x1, i0, i1 in ((-4.2, -1.3, 0, 6), (-1.3, 1.3, 0, 5), (1.3, 3.1, 0, 2)):
            A, B, C = arc(x0, 2.27), arc((x0 + x1) / 2, 2.18, drop=0.35), arc(x1, 2.27)
            for P, Q in ((A, B), (B, C)):
                for i in range(i0, i1):
                    q = [P[i], P[i + 1], Q[i + 1], Q[i]]
                    poly('plotno', q)
                    poly('plotno', [(v[0], v[1] * 0.97, 3.55 + (v[2] - 3.55) * 0.97) for v in reversed(q)])
        wheel((2.8, -2.75, 1.1), 1.75, (math.pi / 2, 0, 0))
        wheel((-2.8, -2.75, 1.1), 1.75, (math.pi / 2, 0, 0))
        wheel((-2.8, 2.75, 1.1), 1.75, (math.pi / 2, 0, 0))
        beam('belki', (4.4, 0.6, 1.4), (8.6, 0.9, 0.35), 0.34)
        beam('belki', (4.4, -0.6, 1.4), (8.6, -0.3, 0.2), 0.34)
    def at(dx, dy):
        return (cx + dx, cy + dy, T(cx + dx, cy + dy) - 0.05)
    wheel((cx + 1.5, cy - 5.0, T(cx + 1.5, cy - 5.0) + 0.45), 1.75, (0.16, 0.1, 0))
    trunk(at(6.4, -5.4), 0.5, 1.0, True)
    trunk(at(8.0, -1.6), 1.9, 0.9, False, 'malowane')
    trunk(at(-2.6, -5.8), -0.4, 0.85, False, 'beczka')
    crate((cx - 5.6, cy - 4.2, T(cx - 5.6, cy - 4.2) + 0.95), 2.0, 0.5)
    mini_lantern((cx - 5.6, cy - 4.2, T(cx - 5.6, cy - 4.2) + 2.6), 1.1)
    LIGHTS.append(((cx - 5.6, cy - 5.6, T(cx - 5.6, cy - 5.6) + 3.0), 420, COLD))
    barrel((cx + 6.6, cy + 2.8, T(cx + 6.6, cy + 2.8) + 0.85), 2.4, 0.9, (math.pi / 2, 0, 0.9))
    sack(at(5.4, 0.9), 0.75, seed=11)
    sack(at(2.6, -7.0), 0.65, seed=12, m='beczka')
    # walking sticks left leaning on the trunk's side, a fallen hat
    x, y, z = at(9.2, -4.4)
    cyl('kora2', (x, y, z), 0.85, 0.12, 8)
    cyl('kora2', (x, y, z + 0.1), 0.45, 0.6, 7, 0.32)

# ---------------------------------------------------------------- the giant tree
def chain(m, p0, d0, L, r0, r1, segs, rr, wob=0.35, n=7, up=0.0):
    p = Vector(p0)
    d = Vector(d0).normalized()
    line = [p]
    for i in range(segs):
        d = (d + Vector((rr.uniform(-wob, wob), rr.uniform(-wob, wob), rr.uniform(-wob, wob) * 0.5 + up))).normalized()
        p = p + d * (L / segs)
        line.append(p)
    # one skin along the whole bough (no hidden ends between its pieces)
    loops, side = [], None
    for i, c in enumerate(line):
        t = (line[min(i + 1, segs)] - line[max(i - 1, 0)]).normalized()
        side = (t.orthogonal() if side is None else side - t * side.dot(t)).normalized()
        up = t.cross(side)
        r = r0 + (r1 - r0) * i / segs
        loops.append([c + (side * math.cos(2 * math.pi * k / n) + up * math.sin(2 * math.pi * k / n)) * r for k in range(n)])
    loft(loops, lambda c, nrm, k: m)
    return p, d


def leaf_blob(c, s, seed, m=None):
    rr = random.Random(seed)
    m = m or rr.choice(('lisc', 'lisc2', 'lisc3', 'lisc4'))
    blob(m, c, (s * rr.uniform(0.9, 1.15), s * rr.uniform(0.9, 1.15), s * rr.uniform(0.5, 0.68)), seed, 19 if s > 4 else 14,
         (0, 0, rr.uniform(0, 6.28)))


TREE_S = 1.45


def giant_tree():
    global G
    G = 'drzewo'
    with place((TRX, TRY, H(TRX, TRY))):
        with scaled(TREE_S):
            giant_tree_body()


def gz(lx, ly):
    """Ground height in the giant tree's scaled local frame."""
    return (H(TRX + lx * TREE_S, TRY + ly * TREE_S) - H(TRX, TRY)) / TREE_S


def giant_tree_body():
    rr = random.Random(57)
    x0 = y0 = z0 = 0.0
    face = math.atan2(-TRY, -TRX)  # towards the junction
    # trunk: fat, twisting, leaning a little over the plaza
    lean = Vector((math.cos(face) * 0.12, math.sin(face) * 0.12, 1)).normalized()
    p = Vector((x0, y0, z0 - 1.5))
    rad = [4.6, 4.0, 3.5, 3.1, 2.8]
    for i, h in enumerate((4.0, 4.0, 3.5, 3.0)):
        q = p + lean * h + Vector((rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), 0))
        limb('kora', p, q, rad[i], rad[i + 1], 9)
        p = q
    top = p
    # bark ridges (twisted lumps) up the trunk
    for k in range(9):
        a = k * 0.7 + 0.3
        z = z0 + 0.5 + k * 1.3
        rk = 4.1 - k * 0.15
        blob('kora2', (x0 + rk * math.cos(a), y0 + rk * math.sin(a), z), (0.9, 0.9, 1.6), 5700 + k, 8, (0, 0, a))
    # the hollow, facing the plaza, with glowing mushrooms in it
    hx, hy = x0 + 4.0 * math.cos(face), y0 + 4.0 * math.sin(face)
    blob('dziupla', (hx, hy, z0 + 2.4), (0.45, 1.3, 1.9), 5800, 12, (0, 0, face))
    for k in range(3):
        mushroom((hx + 0.6 * math.cos(face) + rr.uniform(-0.3, 0.3), hy + 0.6 * math.sin(face) + rr.uniform(-0.3, 0.3),
                  z0 + 0.4), 0.45 + 0.15 * k, glow=True, seed=k)
    # buttress roots spreading over the mound, two long ones snaking towards the plaza
    for k in range(9):
        a = 2 * math.pi * k / 9 + rr.uniform(-0.2, 0.2)
        L = rr.uniform(8, 12)
        pa = Vector((x0 + 2.8 * math.cos(a), y0 + 2.8 * math.sin(a), z0 + 2.6))
        pm = Vector((x0 + L * 0.5 * math.cos(a), y0 + L * 0.5 * math.sin(a), 0))
        pm.z = gz(pm.x, pm.y) + 0.7
        pe = Vector((x0 + L * math.cos(a), y0 + L * math.sin(a), 0))
        pe.z = gz(pe.x, pe.y) - 0.5
        limb('kora', pa, pm, 1.6, 0.95, 6)
        limb('kora2', pm, pe, 0.95, 0.3, 6)
    for k, da in enumerate((-0.35, 0.3)):
        a = face + da
        p = Vector((x0 + 9 * math.cos(a), y0 + 9 * math.sin(a), 0))
        p.z = gz(p.x, p.y) - 0.1
        for s in range(4):
            q = p + Vector((3.4 * math.cos(a + 0.3 * math.sin(s * 2.1 + k)), 3.4 * math.sin(a + 0.3 * math.sin(s * 2.1 + k)), 0))
            q.z = gz(q.x, q.y) + (0.35 if s % 2 == 0 else -0.25)
            limb('kora2', p, q, 0.7 - s * 0.1, 0.6 - s * 0.1, 5)
            p = q
    # boughs: three big limbs, each forking; crown blobs at the ends, two dead bare limbs
    ends = []
    for k, (ang, el, L) in enumerate(((face + 0.5, 0.55, 11), (face + 2.6, 0.75, 10), (face - 1.9, 0.6, 11),
                                      (face - 0.4, 1.05, 9))):
        d = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el)))
        e, dd = chain('kora', top, d, L, 2.2, 1.1, 3, rr, 0.22, 7)
        for j in range(3):
            d2 = (dd + Vector((rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), rr.uniform(-0.1, 0.4)))).normalized()
            e2, _ = chain('kora2', e, d2, rr.uniform(5, 7.5), 1.0, 0.35, 2, rr, 0.3, 6)
            ends.append(e2)
    for k, (ang, el) in enumerate(((face + 1.6, 0.35), (face - 2.9, 0.25))):
        d = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el)))
        e, dd = chain('martwe', top + Vector((0, 0, -1.5 - k)), d, 9, 0.9, 0.25, 3, rr, 0.35, 5)
        chain('martwe', e - dd * 2.5, (dd + Vector((0, 0, 0.8))).normalized(), 3.5, 0.3, 0.08, 2, rr, 0.4, 4)
    for k, e in enumerate(ends):
        leaf_blob((e.x, e.y, e.z + 1.0), rr.uniform(4.6, 6.2), 5900 + k)
        if k % 2 == 0:
            leaf_blob((e.x + rr.uniform(-3, 3), e.y + rr.uniform(-3, 3), e.z - 0.6), rr.uniform(3.2, 4.2), 5950 + k)
    leaf_blob((top.x, top.y, top.z + 8.5), 7.0, 5990, 'lisc3')
    # mushrooms climbing the trunk (bracket fungi)
    for k in range(6):
        a = face + 1.2 + k * 0.5
        z = z0 + 3 + k * 1.3
        rk = 3.8 - k * 0.12
        with place((x0 + rk * math.cos(a), y0 + rk * math.sin(a), z), rz=a):
            hull('grzyb' if k % 2 else 'grzyb2', [(0, -0.7, 0), (0, 0.7, 0), (0.9, -0.5, 0.1), (0.9, 0.5, 0.1),
                                                  (0, -0.6, 0.3), (0, 0.6, 0.3), (0.6, 0, 0.35)])


# ---------------------------------------------------------------- the ring of standing stones on its terrace
def standing_stone(c, h, w, d, rz, seed, broken=False, tilt=(0.0, 0.0), runes=0):
    rr = random.Random(seed)
    x, y, z = c
    top = h if not broken else h * rr.uniform(0.45, 0.6)
    with place((x, y, z), rz=rz, rx=tilt[0], ry=tilt[1]):
        pts = [(sx * w / 2 * rr.uniform(0.9, 1.1), sy * d / 2 * rr.uniform(0.85, 1.1), -1.2) for sx in (-1, 1) for sy in (-1, 1)]
        pts += [(sx * w / 2 * rr.uniform(0.85, 1.0), sy * d / 2 * rr.uniform(0.8, 1.0), top * 0.55) for sx in (-1, 1) for sy in (-1, 1)]
        if broken:
            pts += [(sx * w * 0.42, sy * d * 0.4, top * 0.62 + (0.42 * top if sx * (1 if seed % 2 else -1) > 0 else 0) + rr.uniform(-0.25, 0.25))
                    for sx in (-1, 1) for sy in (-1, 1)]
        else:
            pts += [(sx * w * 0.32, sy * d * 0.35, top - 0.3) for sx in (-1, 1) for sy in (-1, 1)] + [(rr.uniform(-0.2, 0.2) * w, 0, top + 0.2)]
        hull('kamien' if seed % 3 else 'kamien3', pts)
        # moss on the top, and climbing one foot unevenly
        if not broken:
            hull('mech_k', [(sx * w * rr.uniform(0.3, 0.37), sy * d * 0.41, top - rr.uniform(0.25, 1.0)) for sx in (-1, 1) for sy in (-1, 1)]
                 + [(sx * w * 0.2, sy * d * 0.3, top + 0.12) for sx in (-1, 1) for sy in (-1, 1)])
        hull('mech_k', [(w * 0.53, sy * d * 0.46, -0.3) for sy in (-1, 1)] + [(-w * 0.1, sy * (d * 0.52), -0.3) for sy in (-1, 1)]
             + [(w * 0.5, -d * 0.3, top * rr.uniform(0.2, 0.4)), (w * 0.52, d * 0.35, top * rr.uniform(0.08, 0.2)),
                (w * 0.1, -d * 0.51, top * 0.1)])
        if runes:  # one round cold stud on the face towards the centre (-y): no strokes, no letters, no groups of dots (Braille)
            stud('runa', (0, -d / 2 - 0.02, 2.3), 0.26, 0.08, 8, (0, 0, -math.pi / 2))


def stone_ring():
    global G
    G = 'krag'
    rr = random.Random(63)
    n = 11
    for k in range(n):
        a = 2 * math.pi * k / n + 0.2 + rr.uniform(-0.08, 0.08)
        r = 11.5 + rr.uniform(-0.4, 0.4)
        x, y = TX + r * math.cos(a), TY + r * math.sin(a)
        if k == 4:  # the fallen one lies on the terrace along the ring
            with place((TX + 12.3 * math.cos(a), TY + 12.3 * math.sin(a), TERR + 0.55), rz=a + math.pi / 2):
                hull('kamien', [(sx * ln, sy * w, zz) for sx, ln, w in ((-1, 3.9, 1.5), (1, 3.4, 1.05)) for sy in (-1, 1) for zz in (-0.9, 0.75 if sx > 0 else 1.0)])
                hull('mech_k', [(-3.4, -1.2, 0.95), (-3.2, 1.3, 0.95), (1.5, 0.8, 0.85), (0.6, -1.0, 0.85), (-2.2, 0.2, 1.12), (0.0, 0.2, 1.02)])
            continue
        broken = k in (2, 8)
        standing_stone((x, y, TERR), rr.uniform(8.4, 11.0), rr.uniform(2.8, 3.4), rr.uniform(1.4, 1.8),
                       a - math.pi / 2, 6300 + k, broken, (rr.uniform(-0.05, 0.05), rr.uniform(-0.06, 0.06)),
                       runes=int(k % 3 == 0))
        if broken:  # the snapped-off top lying by its foot
            rock('kamien3', (x + 2.6 * math.cos(a + 0.6), y + 2.6 * math.sin(a + 0.6), TERR + 0.5), (1.6, 0.9, 0.7), 6400 + k, 10, flat=0.4)
    # the hearth stone in the middle: a low round slab with a ring of glowing glyphs and a cold spiral
    cyl('kamien2', (TX, TY, TERR - 0.3), 3.2, 0.9, 12, 3.0)
    cyl('kamien', (TX, TY, TERR + 0.6), 2.9, 0.12, 12, 2.9)
    for k in range(12):
        a = 2 * math.pi * k / 12
        box('runa' if k % 2 else 'ryt', (TX + 2.45 * math.cos(a), TY + 2.45 * math.sin(a), TERR + 0.74), (0.5, 0.16, 0.05), (0, 0, a + math.pi / 2), keep=(1,))
    for k in range(16):  # spiral of dots
        a = k * 0.62
        rad = 0.25 + k * 0.1
        box('runa', (TX + rad * math.cos(a), TY + rad * math.sin(a), TERR + 0.74), (0.16, 0.16, 0.05), keep=(1,))
    # the terrace's retaining wall of dry stones on its slope (gap for the steps) and the steps up from the plaza
    u = Vector((-TX, -TY, 0)).normalized()
    sa = math.atan2(u.y, u.x)
    for k in range(34):
        a = sa + 0.42 + (2 * math.pi - 0.84) * k / 33
        x, y = TX + 15.2 * math.cos(a), TY + 15.2 * math.sin(a)
        if math.hypot(x, y) > 56:
            continue
        rock('kamien2' if k % 2 else 'kamien', (x, y, TERR - 0.9), (1.5, 1.0, 1.4), 6500 + k, 8, flat=0.5)
    nst = 6
    for k in range(nst):
        dd = 15.4 + k * 1.15
        x, y = TX + u.x * dd, TY + u.y * dd
        zt = TERR - (k + 0.5) * TERR / (nst + 0.3)
        with place((x, y, 0), rz=sa):
            boxr('kamien3' if k % 2 else 'kamien', -0.6, 0.6, -3.2, 3.2, -1.5, zt)
            boxr('mech_k', -0.62, -0.2, -3.25, -2.5, zt - 0.6, zt + 0.06)
    for s in (-1, 1):  # cheek stones beside the steps, each with a glowing rune stone
        with place((TX + u.x * 15.6, TY + u.y * 15.6, 0), rz=sa):
            rock('kamien', (0.4, s * 4.4, TERR - 0.6), (1.6, 1.1, 2.0), 6600 + s, 10, flat=0.4)
    for k in range(4):  # mossy rubble on the terrace
        a = rr.uniform(0, 6.28)
        r = rr.uniform(5, 8)
        rock('kamien2', (TX + r * math.cos(a), TY + r * math.sin(a), TERR), (0.6, 0.5, 0.35), 6700 + k, 7)


# ---------------------------------------------------------------- the travellers' shelter and the well
SHX, SHY = -32.0, -20.5


def footing(x0, x1, y0, y1, m='kamien2'):
    zs = [H(x, y) for x in (x0, (x0 + x1) / 2, x1) for y in (y0, (y0 + y1) / 2, y1)]
    top = max(zs) + 0.35
    boxr(m, x0, x1, y0, y1, min(zs) - 0.8, top)
    return top


def shelter():
    global G
    G = 'schronienie'
    rr = random.Random(71)
    x0, y0 = SHX, SHY
    W, D = 11.0, 7.0
    fz = footing(x0 - W / 2 - 0.4, x0 + W / 2 + 0.4, y0 - D / 2 - 0.4, y0 + D / 2 + 0.4)
    with place((x0, y0, fz)):
        boxr('deski', -W / 2, W / 2, -D / 2, D / 2, 0, 0.25)  # plank floor
        for i in range(9):
            boxr('belki', -W / 2 + i * W / 8 - 0.05, -W / 2 + i * W / 8 + 0.05, -D / 2, D / 2, 0.25, 0.27)
        eave_f, eave_b = 6.0, 4.6
        posts = [(-W / 2 + 0.3, D / 2 - 0.3, eave_f), (W / 2 - 0.3, D / 2 - 0.3, eave_f), (-W / 2 + 0.3, -D / 2 + 0.3, eave_b),
                 (W / 2 - 0.3, -D / 2 + 0.3, eave_b), (0, -D / 2 + 0.3, eave_b)]
        for px, py, ph in posts:
            boxr('drewno', px - 0.3, px + 0.3, py - 0.3, py + 0.3, 0, ph)
        # top plates
        boxr('belki', -W / 2, W / 2, D / 2 - 0.65, D / 2 + 0.05, eave_f, eave_f + 0.55)
        boxr('belki', -W / 2, W / 2, -D / 2 - 0.05, -D / 2 + 0.65, eave_b, eave_b + 0.55)
        for sx in (-1, 1):
            beam('belki', (sx * (W / 2 - 0.3), -D / 2 + 0.3, eave_b + 0.4), (sx * (W / 2 - 0.3), D / 2 - 0.3, eave_f + 0.4), 0.5)
        # back wall and side walls: vertical planks only
        nb = 18
        for i in range(nb):
            xx = -W / 2 + 0.3 + (W - 0.6) * (i + 0.5) / nb
            boxr('stare' if i % 3 else 'stare2', xx - 0.29, xx + 0.29, -D / 2 + 0.05, -D / 2 + 0.3, 0.25, eave_b - rr.uniform(0, 0.15), keep=(2, 4))
        for sx in (-1, 1):
            for i in range(7):
                yy = -D / 2 + 0.6 + (D - 1.6) * (i + 0.5) / 7
                hgt = 2.6 if yy > 0.6 else eave_b - 0.2
                boxr('stare' if i % 2 else 'stare2', sx * (W / 2 - 0.3) - 0.12, sx * (W / 2 - 0.3) + 0.12, yy - 0.37, yy + 0.37, 0.25, hgt, keep=(1, 3, 5))
        # mono-pitch shingle roof sloping to the back, overhanging all round
        zf, zb = eave_f + 0.9, eave_b + 0.75
        ov = 1.4
        hull('gont', [(sx * (W / 2 + ov), yy, zz + dz) for sx in (-1, 1)
                      for yy, zz in ((D / 2 + ov, zf + 0.25), (-D / 2 - ov, zb - 0.25)) for dz in (0, 0.35)])
        for i in range(6):  # shingle courses
            t = (i + 0.5) / 6
            yy = D / 2 + ov - t * (D + 2 * ov)
            zz = zf + 0.25 + (zb - zf - 0.5) * t + 0.42
            beam('gont2', (-(W / 2 + ov + 0.05), yy, zz), ((W / 2 + ov + 0.05), yy, zz), 0.16, 0.5)
        boxr('belki', -(W / 2 + ov + 0.1), W / 2 + ov + 0.1, D / 2 + ov - 0.2, D / 2 + ov + 0.1, zf - 0.05, zf + 0.6)
        # bench along the back wall, a small table, a lantern on a shelf, firewood, a barrel and a sack
        boxr('deski', -W / 2 + 0.8, W / 2 - 0.8, -D / 2 + 0.4, -D / 2 + 1.7, 1.7, 2.05)
        for xx in (-W / 2 + 1.3, 0, W / 2 - 1.3):
            boxr('belki', xx - 0.2, xx + 0.2, -D / 2 + 0.6, -D / 2 + 1.5, 0.25, 1.7)
        boxr('deski', -1.4, 1.4, -0.2, 1.4, 2.5, 2.75)
        for sx in (-1, 1):
            boxr('belki', sx * 1.0 - 0.18, sx * 1.0 + 0.18, 0.4, 0.8, 0.25, 2.5)
        cyl('grzyb2', (0.6, 0.6, 2.75), 0.14, 0.45, 5)
        flame((0.6, 0.6, 3.2), 0.2)
        boxr('belki', -2.2, 0.2, -D / 2 + 0.3, -D / 2 + 0.95, 3.9, 4.05)  # shelf
        lantern((-1.0, -D / 2 + 0.65, 4.55), 0.9, glass='ogien')
        boxr('kamien2', W / 2 + 0.41, W / 2 + 3.15, -D / 2 + 0.4, -D / 2 + 5.0, -1.8, 0.1)  # its footing
        for k in range(4):  # firewood stack against the east wall, outside
            for j in range(5 - k):
                cyl('polana', (W / 2 + 0.75, -D / 2 + 1.0 + j * 0.85 + k * 0.42, 0.45 + k * 0.72), 0.38, 2.3, 6,
                    None, (0, math.pi / 2, 0))
                poly('sloj', [(W / 2 + 0.75 + 2.32, -D / 2 + 1.0 + j * 0.85 + k * 0.42 + 0.3 * math.cos(math.pi * i / 3), 0.45 + k * 0.72 + 0.3 * math.sin(math.pi * i / 3))
                              for i in range(6)])
        barrel((-W / 2 + 1.3, D / 2 - 1.2, 0.25), 2.6, 0.95)
        sack((-W / 2 + 2.9, D / 2 - 0.9, 0.25), 0.8, seed=3)
    # lantern post at the shelter's front corner by the road
    lantern_post((x0 - W / 2 - 1.0, y0 + D / 2 + 1.6), 6.5, 'ogien')


def well():
    global G
    G = 'studnia'
    x0, y0 = -18.5, -33.0
    z0 = H(x0, y0)
    n = 10
    for row in range(3):
        for i in range(n):
            a = 2 * math.pi * (i + (0.5 if row % 2 else 0)) / n
            with place((x0, y0, z0 - 0.4 + row * 0.85), rz=a):
                boxr('kamien' if (i + row) % 3 else 'kamien3', 2.05, 2.95, -0.72, 0.72, 0, 0.82)
    cyl('kamien2', (x0, y0, z0 + 2.15), 3.15, 0.35, n, 3.0, (0, 0, math.pi / n))
    cyl('mech_k', (x0, y0, z0 + 2.5), 3.0, 0.06, n, 2.6, (0, 0, math.pi / n))
    cyl('woda', (x0, y0, z0 + 0.5), 2.1, 0.05, 10)
    # a plank lid half drawn over the shaft, a bucket and a coil of rope on the rim
    with place((x0 - 0.7, y0, z0 + 2.5), rz=0.25):
        for i in range(5):
            boxr('stare' if i % 2 else 'stare2', -2.2 + i * 0.66, -1.62 + i * 0.66, -2.3, 2.3, 0, 0.18)
        boxr('belki', -2.2, 1.1, -1.6, -1.15, 0.18, 0.36)
        boxr('belki', -2.2, 1.1, 1.15, 1.6, 0.18, 0.36)
    cyl('beczka', (x0 + 2.3, y0 + 1.4, z0 + 2.5), 0.6, 1.0, 8, 0.75)
    cyl('obrecz', (x0 + 2.3, y0 + 1.4, z0 + 3.3), 0.78, 0.12, 8)
    cyl('woda', (x0 + 2.3, y0 + 1.4, z0 + 3.42), 0.66, 0.02, 8)
    for k in range(3):
        cyl('lina', (x0 + 2.2, y0 - 1.6, z0 + 2.52 + k * 0.16), 0.75 - k * 0.12, 0.14, 8, None)
    # a stone trough beside it
    with place((x0 + 4.5, y0 - 2.6, H(x0 + 4.5, y0 - 2.6)), rz=0.5):
        boxr('kamien2', -2.0, 2.0, -0.8, 0.8, -0.3, 1.0)
        boxr('woda', -1.7, 1.7, -0.55, 0.55, 0.85, 0.9)


# ---------------------------------------------------------------- lanterns, waystones, rocks, trees, mushrooms
POSTS = ((-17, 6.0), (-44, -14.5), (17, 4.5), (43, -1.0), (-5.5, 17), (19, 40), (0.5, -24), (-10.5, -52))


def lantern_post(xy, h=6.5, glass='zimne'):
    x, y = xy
    z = H(x, y)
    rock('kamien2', (x, y, z + 0.1), (0.9, 0.9, 0.5), int(x * 7 + y * 3) % 997, 8, flat=0.4)
    cyl('belki', (x, y, z - 0.5), 0.28, h + 0.5, 6, 0.22)
    cyl('belki', (x, y, z + h - 0.05), 0.42, 0.25, 6)
    lantern((x, y, z + h + 0.75), 1.2, glass=glass)


def mushroom(c, s=1.0, glow=False, seed=0):
    rr = random.Random(seed * 31 + 7)
    x, y, z = c
    tl = (rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), 0)
    cyl('grzyb2', (x, y, z - 0.1), 0.16 * s, 0.9 * s, 4, 0.12 * s, tl)
    cap = 'grzyb_sw' if glow else 'grzyb'
    cyl(cap, (x + tl[1] * -0.8 * s, y + tl[0] * 0.8 * s, z + 0.75 * s), 0.55 * s, 0.35 * s, 6, 0.0, tl)


def mushroom_patch(x, y, n, seed, glow_every=3, spread=1.6):
    rr = random.Random(seed)
    for k in range(n):
        px, py = x + rr.uniform(-spread, spread), y + rr.uniform(-spread, spread)
        mushroom((px, py, H(px, py)), rr.uniform(0.5, 1.15), glow=(k % glow_every == 0), seed=seed + k)


def fern(x, y, s, seed):
    rr = random.Random(seed)
    z = H(x, y)
    for k in range(6):
        a = 2 * math.pi * k / 6 + rr.uniform(-0.3, 0.3)
        L = s * rr.uniform(1.6, 2.2)
        d = (math.cos(a), math.sin(a))
        hull('paproc' if k % 2 else 'paproc2', [(x, y, z), (x + d[0] * L * 0.5 - d[1] * 0.35 * s, y + d[1] * L * 0.5 + d[0] * 0.35 * s, z + L * 0.55),
                                               (x + d[0] * L * 0.5 + d[1] * 0.35 * s, y + d[1] * L * 0.5 - d[0] * 0.35 * s, z + L * 0.55),
                                               (x + d[0] * L, y + d[1] * L, z + L * 0.25)])


def face_rz(fx, fy):
    """rz that turns a stone's carved face (local -y) towards direction (fx, fy)."""
    return math.atan2(fx, -fy)


def waystone(x, y, rz, h, seed):
    z = H(x, y)
    standing_stone((x, y, z), h, 1.7, 1.0, rz, seed, runes=1)


def fir(x, y, h, seed, z=None):
    rr = random.Random(seed)
    z = H(x, y) - 0.6 if z is None else z
    limb('kora', (x, y, z), (x, y, z + h * 0.35), 0.6, 0.45, 6)
    tiers = 4
    for k in range(tiers):
        zb = z + h * (0.18 + 0.19 * k)
        r = h * (0.32 - 0.06 * k)
        cyl(('igly', 'igly2', 'lisc2')[k % 3], (x, y, zb), r, h * 0.3, 7, 0.0, (0, 0, rr.uniform(0, 1)))


def old_tree(x, y, h, seed, dead=False, z=None):
    rr = random.Random(seed)
    z = H(x, y) - 0.6 if z is None else z
    top, d = chain('kora' if not dead else 'martwe', (x, y, z), (0, 0, 1), h * 0.55, 1.2, 0.7, 3, rr, 0.12, 6)
    for k in range(3 if not dead else 4):
        a = 2 * math.pi * k / 3 + rr.uniform(-0.4, 0.4)
        dd = Vector((math.cos(a) * 0.7, math.sin(a) * 0.7, 0.8))
        e, _ = chain('kora2' if not dead else 'martwe', top, dd, h * 0.35, 0.6, 0.15, 2, rr, 0.3, 5)
        if not dead:
            leaf_blob((e.x, e.y, e.z + 0.8), h * 0.22, seed * 10 + k)
    if not dead:
        leaf_blob((top.x, top.y, top.z + h * 0.32), h * 0.26, seed * 10 + 9)


def outcrop(x, y, s, seed, n=4):
    rr = random.Random(seed)
    for k in range(n):
        px, py = x + rr.uniform(-s, s), y + rr.uniform(-s, s)
        sz = s * rr.uniform(0.45, 0.9)
        rock('kamien2' if k % 2 else 'kamien', (px, py, H(px, py) + sz * 0.15), (sz * 1.3, sz, sz * rr.uniform(0.7, 1.2)), seed * 10 + k, 10, flat=0.3)
        if k == 0:
            hull('mech_k', [(px + rr.uniform(-sz, sz) * 0.8, py + rr.uniform(-sz, sz) * 0.7, H(px, py) + sz * rr.uniform(0.6, 1.0)) for _ in range(7)])


# the bank's trees (x, y, height); v02: none in the sight lines from the east road and from the cult's yard to the Guide
FIRS = ((-58, 28, 22), (-62, -26, 20), (-40, -50, 19), (12, -63, 21), (44, -48, 18), (50, -38, 21), (-30, 58, 21),
        (36, 58, 20), (-56, 46, 18), (2, 63, 17))
# behind the cult's yard (its own ground's height): x, y, height, dead
YARD_TREES = ((154.0, 44.0, 24, 0), (151.5, 29.5, 20, 0), (114.5, 94.5, 23, 0), (136.0, 71.0, 17, 1))
OLD_TREES = ((-46, -34, 15), (-18, 58, 15), (54, 44, 13))
SNAGS = ((22, -58, 11), (-58, 4, 10), (40, 47, 9), (62, 12, 14))


def dressing():
    rr = random.Random(83)
    global G
    # lantern posts along the roads (lanterns stand on the posts, nothing hangs)
    G = 'latarnie'
    for xy in POSTS:
        lantern_post(xy)
    # waystones at the four road mouths and two by the plaza
    G = 'runy'
    for k, (rd, side) in enumerate((('W', 1), ('E', -1), ('N', 1), ('S', -1))):
        name, hw, pts = [r for r in ROADS if r[0] == rd][0]
        p = Vector((*pts[-2], 0)).lerp(Vector((*pts[-1], 0)), 0.15)
        q = Vector((*pts[-1], 0)) - Vector((*pts[-2], 0))
        nrm = Vector((-q.y, q.x, 0)).normalized()
        s = p + nrm * side * (hw + 2.6)
        waystone(s.x, s.y, face_rz(-nrm.x * side, -nrm.y * side), 4.6 + (k % 2) * 0.8, 7100 + k)
    waystone(-12.0, 13.5, face_rz(12.0, -13.5), 3.6, 7110)
    milestones()
    waystone(13.5, -15.5, face_rz(-13.5, 15.5), 3.2, 7111)
    # rocks: outcrops on the bank, rock faces flanking the road cuttings
    G = 'skaly'
    for k, (x, y, s) in enumerate(((-60, 14, 3.4), (-52, -36, 3.0), (-4, -62, 3.2), (30, -54, 3.6), (58, -36, 3.0),
                                   (60, 18, 3.4), (-14, 60, 3.0), (48, 50, 3.2), (-46, 44, 2.6), (64, -2, 2.4), (57, 21, 3.4), (62, 27, 2.6), (56, 10, 2.4))):
        outcrop(x, y, s, 7200 + k)
    for name, hw, pts in ROADS:
        p = Vector((*pts[-2], 0))
        q = Vector((*pts[-1], 0)) - p
        nrm = Vector((-q.y, q.x, 0)).normalized()
        for t in (0.35, 0.7):
            c = p + q * t
            for s in (-1, 1):
                e = c + nrm * s * (hw + 5.5)
                if e.length > RMAX - 1:
                    continue
                rock('kamien2', (e.x, e.y, H(e.x, e.y) * 0.6), (2.6, 2.0, 2.6), int(7300 + t * 10 + s + hw * 7), 10, flat=0.3)
    # trees on the bank: firs, old broadleaves and a few dead snags; a fallen log in the clearing's edge
    G = 'drzewa'
    for k, (x, y, h) in enumerate(FIRS):
        fir(x, y, h, 7400 + k)
    for k, (x, y, h) in enumerate(OLD_TREES):
        old_tree(x, y, h, 7500 + k)
    for k, (x, y, h) in enumerate(SNAGS):
        old_tree(x, y, h, 7600 + k, dead=True)
    for k, (x, y, h, dead) in enumerate(YARD_TREES):
        if dead:
            old_tree(x, y, h, 7650 + k, True, T(x, y) - 1.0)
        else:
            fir(x, y, h, 7650 + k, T(x, y) - 1.0)
    lx, ly = 37.0, -24.0
    a, b = Vector((lx - 6.6, ly - 2.4, 0)), Vector((lx + 6.6, ly + 2.4, 0))
    a.z, b.z = H(a.x, a.y) + 1.0, H(b.x, b.y) + 0.85
    limb('kora', a, b, 1.2, 0.95, 7)
    limb('kora2', a - (b - a).normalized() * 0.4, a, 1.25, 1.25, 7)
    cyl('sloj', tuple(a - (b - a).normalized() * 0.45), 1.12, 0.05, 7, None, (0, math.pi / 2, math.atan2(b.y - a.y, b.x - a.x)))
    m = a.lerp(b, 0.6)
    limb('martwe', m, m + Vector((-0.8, 2.4, 2.2)), 0.35, 0.12, 5)
    mushroom_patch(lx - 2, ly + 1.8, 5, 7700)
    # roots, mushrooms and ferns all over
    G = 'grzyby'
    for k, (x, y, n) in enumerate(((-26, 18, 7), (-44, 18, 6), (-30, 36, 5), (-20, 28, 4), (24, 26, 4),
                                   (-28, -26, 4), (36, -13, 3), (10, -40, 4), (28, 47, 4),
                                   (50, 22, 3), (-8, 44, 4), (-36, -40, 4))):
        mushroom_patch(x, y, max(2, n - 3), 7800 + k * 17, glow_every=2 if k < 5 else 3)
    # a fairy ring of pale mushrooms in the open south-east (walk-through, no collision)
    for k in range(7):
        a = 2 * math.pi * k / 7
        x, y = 26 + 5.5 * math.cos(a), -27 + 5.5 * math.sin(a)
        mushroom((x, y, H(x, y)), 0.55 + 0.15 * (k % 3), glow=(k % 2 == 0), seed=7900 + k)
    for k, (x, y) in enumerate(((-24, 12), (-22, 40), (-44, 38), (22, 18), (46, 18), (-40, -8), (-24, -40),
                                (8, -48), (46, -8), (-52, -24), (-6, 50), (52, -14))):
        fern(x, y, rr.uniform(0.9, 1.3), 8000 + k)
    G = 'korzenie'
    for k, (x, y, a, L) in enumerate(((-55, -30, 0.6, 9), (-6, 56, -1.4, 8), (54, 26, 3.6, 7),
                                      (20, 56, -2.2, 7))):
        p = Vector((x, y, 0))
        for s in range(4):
            q = p + Vector((L / 4 * math.cos(a + 0.4 * math.sin(s * 1.7)), L / 4 * math.sin(a + 0.4 * math.sin(s * 1.7)), 0))
            limb('kora2', (p.x, p.y, H(p.x, p.y) + (0.3 if s % 2 else -0.1)), (q.x, q.y, H(q.x, q.y) + (-0.1 if s % 2 else 0.3)),
                 0.55 - s * 0.09, 0.46 - s * 0.09, 5)
            p = q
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
    if name in ALPHA:
        p.inputs['Alpha'].default_value = ALPHA[name]
        p.inputs['Roughness'].default_value = 1.0
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def cull_unseen():
    """Drops every face nobody can see: buried, or shut in by the model's own stones (rays from nine points of a triangle
    over its outer side; a face stays when one of them gets 7 studs away). The game's ground counts as a wall."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []

    def add(pts):
        F.append(tuple(range(len(V), len(V) + len(pts))))
        V.extend(pts)
    for g in BM:
        for m, b in BM[g].items():
            b.normal_update()
            for f in b.faces:
                add([v.co.copy() for v in f.verts])
    rows, st = _T['rows'], _T['step']
    for k in range(len(rows) - 1):
        for i in range(len(rows[0]) - 1):
            x, y = _T['x0'] + i * st, _T['y0'] + k * st
            if math.hypot(x + 1, y + 1) < RMAX - 4:
                continue  # (under the bowl's own ground)
            add([Vector((x + a * st, y + b_ * st, rows[k + b_][i + a])) for a, b_ in ((0, 0), (1, 0), (1, 1), (0, 1))])
    tree = BVHTree.FromPolygons(V, F)
    N = 56
    dirs = []
    for i in range(N):
        z = (i + 0.5) / N
        a = i * 2.39996
        dirs.append((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))
    cut = {}
    for g in BM:
        for m, b in BM[g].items():
            gone = []
            for f in b.faces:
                n = f.normal
                if n.length < 0.5:
                    gone.append(f)
                    continue
                M = n.to_track_quat('Z', 'Y').to_matrix()
                D = [M @ Vector(d) for d in dirs]
                c = f.calc_center_median()
                vs = [v.co for v in f.verts]
                pts = [c] + [c.lerp(v, 0.93) for v in vs] + [c.lerp((vs[i] + vs[i - 1]) / 2, 0.93) for i in range(len(vs))] + [c.lerp(v, 0.5) for v in vs]
                if n.z < -0.9 and all((tree.ray_cast(p + n * 0.012, Vector((0, 0, -1)), 0.8)[0] is not None) for p in pts):
                    gone.append(f)      # an underside a hand over a floor
                    continue
                if not any(tree.ray_cast(p + n * 0.012, d, 7.0)[0] is None for p in pts for d in D):
                    gone.append(f)
            cut[g] = cut.get(g, 0) + sum(len(f.verts) - 2 for f in gone)
            bmesh.ops.delete(b, geom=gone, context='FACES')
    print('CULLED', sum(cut.values()), cut)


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
    stops = [(0.0, '#B07A62'), (0.05, '#7A6670'), (0.16, '#46506A'), (0.4, '#262C46'), (1.0, '#121628')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1




# ---------------------------------------------------------------- render-only context
FIGS = [(89.0, -19.0, 2.9), (11.0, -14.5, 2.4), (80.0, 76.0, 0.5), (112.0, 12.0, 1.6)]


def ground_z(x, y):
    """The game's ground (T) inside the dump's window, its edge's height beyond."""
    return T(x, y)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    # the game's own ground round the bowl (teren_podworza.json), carried on at its edge's height
    rows, st = _T['rows'], _T['step'] * 2
    xs = [-900] + [_T['x0'] + st * i for i in range((len(rows[0]) - 1) // 2 + 1)] + [900]
    ys = [-900] + [_T['y0'] + st * i for i in range((len(rows) - 1) // 2 + 1)] + [900]
    for a in range(len(xs) - 1):
        for b_ in range(len(ys) - 1):
            q = [(xs[a], ys[b_]), (xs[a + 1], ys[b_]), (xs[a + 1], ys[b_ + 1]), (xs[a], ys[b_ + 1])]
            poly('c_ground', [(x, y, ground_z(x, y)) for x, y in q])
    # the roads running on into the forest
    for name, hw, pts in ROADS:
        p = Vector((*pts[-2], 0))
        d = (Vector((*pts[-1], 0)) - p).normalized()
        if name in 'EW':
            d = Vector((1 if name == 'E' else -1, 0, 0))
            p = Vector((*pts[-1], 0)) - d * 24
        nrm = Vector((-d.y, d.x, 0))
        A, B = [], []
        for k in range(44):
            c = p + d * ((31 if name in 'EW' else 30) + k * 5)
            for L, sg in ((A, 1), (B, -1)):
                q = c + nrm * sg * hw
                L.append((q.x, q.y, ground_z(q.x, q.y) + 0.1))
        strip('c_road', A, B, closed=False)

    def on_road(x, y):
        for name, hw, pts in ROADS:
            p = Vector((*pts[-2], 0))
            d = (Vector((*pts[-1], 0)) - p).normalized()
            v = Vector((x, y, 0)) - p
            t = v.dot(d)
            if t > -10 and (v - d * t).length < hw + 9:
                return True
        return False

    # the dark forest round the clearing: firs and broadleaves
    k = 0
    while k < 260:
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(76, 300)
        x, y = d * math.cos(a), d * math.sin(a)
        if on_road(x, y):
            continue
        if any(math.hypot(x - cx, y - cy) < r for cx, cy, r in ((108, 34, 50), (80, 76, 38), (114, -10, 34), (77, 3, 20), (125, -50, 30), (140, -80, 36))):
            continue
        h = rr.uniform(18, 30)
        if k % 3:
            z = ground_z(x, y) - 0.5
            cyl('c_trunk', (x, y, z), 0.7, h * 0.3, 5, 0.5)
            for t in range(3):
                cyl('c_fir' if (k + t) % 2 else 'c_fir2', (x, y, z + h * (0.2 + 0.22 * t)), h * (0.3 - 0.07 * t), h * 0.34, 7, 0.0)
        else:
            z = ground_z(x, y) - 0.5
            cyl('c_trunk', (x, y, z), 0.9, h * 0.6, 5, 0.6)
            blob('c_leaf', (x, y, z + h * 0.75), (h * 0.3, h * 0.3, h * 0.24), 3000 + k, 12)
        k += 1
    # far hills, and the red Blood Cliffs to the east
    for k in range(16):
        a = 2 * math.pi * k / 16 + rr.uniform(-0.1, 0.1)
        d = rr.uniform(520, 700)
        cyl('c_hill' if k % 2 else 'c_hill2', (d * math.cos(a), d * math.sin(a), -5), rr.uniform(180, 260), rr.uniform(60, 120), 7, 20)
    for k in range(9):
        y = -260 + k * 60 + rr.uniform(-10, 10)
        pass
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, (H(fx, fy) if math.hypot(fx, fy) < 66 else ground_z(fx, fy)) + 0.2), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
    # ground mist standing in the bowl (render only; in the game it is the area's mist effect)


def mist_volume(coll):
    b = bmesh.new()
    bmesh.ops.create_cone(b, cap_ends=True, segments=32, radius1=135, radius2=135, depth=9.0)
    bmesh.ops.translate(b, verts=b.verts, vec=Vector((40, 14, 4.6)))
    me = bpy.data.meshes.new('mist')
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new('mist', me)
    coll.objects.link(ob)
    m = bpy.data.materials.new('mist')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.0
    mr.inputs['From Max'].default_value = 1.0
    mr.inputs['To Min'].default_value = float(arg('--mist', '0.014'))
    mr.inputs['To Max'].default_value = 0.0
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    # fade out towards the cylinder's side: radial distance of the generated XY from the middle
    vm = nt.nodes.new('ShaderNodeVectorMath')
    vm.operation = 'SUBTRACT'
    vm.inputs[1].default_value = (0.5, 0.5, 0.0)
    sep2 = nt.nodes.new('ShaderNodeSeparateXYZ')
    cmb = nt.nodes.new('ShaderNodeCombineXYZ')
    ln = nt.nodes.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    fade = nt.nodes.new('ShaderNodeMapRange')
    fade.interpolation_type = 'SMOOTHSTEP'
    fade.inputs['From Min'].default_value = 0.36
    fade.inputs['From Max'].default_value = 0.5
    fade.inputs['To Min'].default_value = 1.0
    fade.inputs['To Max'].default_value = 0.0
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Generated'], vm.inputs[0])
    nt.links.new(vm.outputs[0], sep2.inputs[0])
    nt.links.new(sep2.outputs['X'], cmb.inputs['X'])
    nt.links.new(sep2.outputs['Y'], cmb.inputs['Y'])
    nt.links.new(cmb.outputs[0], ln.inputs[0])
    nt.links.new(ln.outputs['Value'], fade.inputs['Value'])
    nt.links.new(mr.outputs['Result'], mul.inputs[0])
    nt.links.new(fade.outputs['Result'], mul.inputs[1])
    nt.links.new(mul.outputs[0], vol.inputs['Density'])
    vol.inputs['Color'].default_value = (*lin('#B8C4DA'), 1)
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    me.materials.append(m)


SHOTS = [
    ((105.0, -25.0, 9.5), (28.0, 4.0, 15.0), 22, 'PERSP'),           # (1) the east road: the Guide, the wreck, the way in
    ((34.0, -25.0, 7.0), (-7.0, 2.0, 19.0), 19, 'PERSP'),            # (2) inside: the junction, the owl signpost
    ((92.0, 44.0, 13.0), (86.0, 92.0, 9.0), 20, 'PERSP'),            # (3) the Elite's place and the elder's throne
    ((165.0, -78.0, 98.0), (48.0, 22.0, 0.0), 26, 'PERSP'),          # (4) from above
    ((-84.0, -18.0, 7.0), (0.0, 0.0, 17.0), 21, 'PERSP'),            # (5) check: the west road
    ((114.0, 20.0, 8.0), (140.0, 38.0, 6.0), 21, 'PERSP'),           # (6) check: the heap
]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 10
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '1.3'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.0
    sun.data.color = (1.0, 0.62, 0.45)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(68), 0, math.radians(-110)), 'XYZ')
    sun.visible_glossy = False
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.5
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(60)), 'XYZ')
    fill.visible_glossy = False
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
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(SHOTS, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 160.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    roads()
    totem()
    guide()
    paving()
    yard()
    caravan()
    giant_tree()
    stone_ring()
    shelter()
    well()
    dressing()
    sc = bpy.context.scene
    model = bpy.data.collections.new('mglisty_rozstaj')
    sc.collection.children.link(model)
    objs = []
    if '--props' in argv:
        return check_props()
    if '--nocull' not in argv:
        cull_unseen()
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
    print('LIGHTS', len(LIGHTS))
    for p, w, _ in LIGHTS:
        print('  LIGHT (%.1f, %.1f, %.1f) %d' % (p[0], p[1], p[2], w))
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
        if MIST:
            mist_volume(ctxc)
        render_all()


main()
