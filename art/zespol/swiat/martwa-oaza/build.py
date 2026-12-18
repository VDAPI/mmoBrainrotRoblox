"""Martwa Oaza v01 (swiat.martwa-oaza): the dead oasis of Spalone Pustkowia (lvl 45-70), a hunting ground.

Once a caravan oasis, now dried out and buried under volcanic ash. In the middle a wide sunken pond basin of cracked,
curling mud plates with the last murky puddle at its lowest point (dead reed stubs, a fish skeleton). Burnt and
dried date palms ring the rim: black charred trunks, grey drooping dead fronds, one snapped, two fallen, smouldering
stumps. East of the pond a dry stone well with a broken winch (snapped axle, frayed rope, bucket, cracked trough).
South-east an abandoned caravan stop inside crumbling mud-brick walls: a torn standing awning, a collapsed awning
draped over cargo, three broken carts (wheel off, on its side, a burnt frame), scattered crates, water jars (whole
and smashed), sacks, a cold fire ring, a broken hitching rail and a carved way-post. North-west the half-sunken ruin
of the old oasis shrine-gate: one standing pillar with invented water-glyph carvings and a turquoise tile band, the
other snapped, the lintel fallen across the stump, buried steps, low walls, a cracked fountain bowl, column drums
and a half-buried stone guardian head. Grey ash dunes on the north and west rims, a big beast skeleton on the open
south sand, bleached skulls, and scorpion / beetle nest holes (mounds with dark burrows, husks) in three clusters.
Wide open sand to the south, west and north-east is left free for monster spawns.

Units: 1 Blender unit = 1 stud. Origin = centre of the pond basin at rim level (0, 6 is the basin centre). The
approach (old caravan trail) comes from -Y (game +Z). Blender Z up, the GLB is Y up. One object per element
group (oaza_<group>), each with its own material slots, object origin = bottom centre; the 1-stud marker cube
`world_dead_oasis_01__ref` sits at the scene origin. The pond basin is modelled 2.4 studs below 0: terrain must
leave the ellipse (x/26)^2 + ((y-6)/19)^2 < 1 open (see WPISY.md).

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
REF = 'world_dead_oasis_01'

PAL = {
    # ash, sand, dry mud
    'popiol': '#A8A097', 'popiol2': '#8E877F', 'popiol3': '#B5AEA4', 'bloto': '#857664', 'bloto2': '#978670', 'bloto3': '#A89A84',
    'bloto_m': '#4E4236', 'szczelina': '#2A231E', 'woda': '#3B4637', 'trzcina': '#7E6E52',
    # palms
    'pien': '#5A4A3C', 'pien2': '#4A3D32', 'wegiel': '#221D1B', 'wegiel2': '#332C28', 'lisc_s': '#8C7C60',
    'lisc_s2': '#6E6250', 'daktyl': '#4A2E22', 'zar': '#FF5A14',
    # stone: bleached sandstone of the shrine, carvings, glazed tiles, basalt, well stone
    'piaskowiec': '#B9A98D', 'piaskowiec2': '#A08F74', 'rzezba': '#5E5042', 'kafel': '#4F8C88', 'kafel2': '#2F5E64',
    'bazalt': '#3E3D44', 'bazalt2': '#55535C', 'kamien': '#857C70', 'kamien2': '#6C645A',
    'cegla': '#A68C6C', 'cegla2': '#8C755A',
    # caravan: grey sun-dried wood, faded canvas, rope, jars
    'drewno': '#7A6A58', 'deski': '#8E7E68', 'belki': '#5A4C3E', 'kora': '#5E5246',
    'p_rdza': '#A8664A', 'p_krem': '#D6C6A2', 'p_nieb': '#5C7686', 'lina': '#A8946C',
    'dzban': '#A8603E', 'dzban2': '#C47C52', 'dzban_c': '#5A3426', 'worek': '#A8966E', 'dywan': '#7A3A30',
    'dywan2': '#C9A46A', 'metal': '#3A3836', 'beczka': '#6E5A44', 'obrecz': '#3A3634',
    # bones, nests
    'kosc': '#E2D9C4', 'kosc2': '#C8BCA2', 'oczodol': '#1A1512', 'czern': '#14110F', 'kopiec': '#7A7064',
    'pancerz': '#2C2830',
}
EMIT = {'zar': 2.6}
ROUGH = {'woda': 0.08, 'kafel': 0.35, 'kafel2': 0.35, 'pancerz': 0.3, 'metal': 0.5}
METAL = {'metal': 0.5}
CTX = {'c_ash': '#8C857D', 'c_ash2': '#7E7870', 'c_ash3': '#9C958C', 'c_trail': '#6E675F', 'c_rock': '#3E3C42',
       'c_rock2': '#4A474E', 'c_far': '#4A4258', 'c_far2': '#3A3448', 'c_volc': '#2E2729', 'c_lava': '#FF6A1F',
       'c_smoke': '#3E383E', 'c_smoke2': '#4A4248', 'c_dead': '#2A2320', 'c_man': '#3C4560'}
EMIT.update({'c_lava': 3.0})
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261218)
LIGHTS = []
PX, PY = 0.0, 6.0          # pond basin centre
ERX, ERY = 26.0, 19.0      # outer lip of the basin (terrain hole)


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


# ---------------------------------------------------------------- pond basin
def ellipse_loop(rx, ry, z, n, seed, jit=0.06, cx=PX, cy=PY):
    rr = random.Random(seed)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + jit * math.sin(3 * a + 0.7) + jit * 0.6 * math.cos(5 * a) + rr.uniform(-jit, jit) * 0.4
        out.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a), z))
    return out


PUD = (-5.0, 3.0, 7.5, 4.6)   # puddle centre x, y and half axes


def in_puddle(x, y, pad=0.0):
    return ((x - PUD[0]) / (PUD[2] + pad)) ** 2 + ((y - PUD[1]) / (PUD[3] + pad)) ** 2 < 1


def pond():
    global G
    G = 'niecka'
    n = 40
    lip = ellipse_loop(ERX, ERY, 0.05, n, 1, 0.04)
    rim = ellipse_loop(ERX - 1.5, ERY - 1.2, 0.35, n, 1, 0.04)
    mid = ellipse_loop(ERX - 4.0, ERY - 3.2, -1.25, n, 1, 0.04)
    low = ellipse_loop(ERX - 6.2, ERY - 5.0, -2.25, n, 1, 0.04)
    flo = ellipse_loop(ERX - 6.6, ERY - 5.4, -2.4, n, 1, 0.04)
    strip('popiol', lip, rim)
    strip('bloto2', rim, mid, mats=lambda i: 'bloto2' if i % 5 else 'popiol2')
    strip('bloto', mid, low)
    strip('bloto_m', low, flo)
    poly('szczelina', list(reversed(flo)))      # dark floor that shows in the cracks
    # old water lines on the bank: thin pale rings
    for k, (rx, ry, z) in enumerate(((ERX - 2.6, ERY - 2.1, -0.35), (ERX - 5.0, ERY - 4.0, -1.68))):
        A = ellipse_loop(rx + 0.25, ry + 0.25, z + 0.18, n, 1, 0.04)
        B = ellipse_loop(rx - 0.25, ry - 0.25, z - 0.12, n, 1, 0.04)
        A = [p for i, p in enumerate(A)]
        for i in range(n):
            if (i * 7 + k * 3) % 11 in (0, 4, 5, 8):
                continue
            strip('bloto3', A[i:i + 2] if i < n - 1 else [A[i], A[0]], B[i:i + 2] if i < n - 1 else [B[i], B[0]], closed=False)
    # cracked mud plates: strongly jittered vertex grid, cells shrunk to leave cracks, some split, edges curling up
    rr = random.Random(11)
    frx, fry = ERX - 6.2, ERY - 5.0
    step = 2.7
    nx, ny = int(2 * frx / step) + 2, int(2 * fry / step) + 2
    V = [[(PX - frx + i * step + rr.uniform(-0.38, 0.38) * step, PY - fry + j * step + rr.uniform(-0.38, 0.38) * step)
          for j in range(ny + 1)] for i in range(nx + 1)]

    def plate(poly2, e):
        cx = sum(p[0] for p in poly2) / len(poly2)
        cy = sum(p[1] for p in poly2) / len(poly2)
        k = rr.uniform(0.8, 0.88)
        top = -2.16 + rr.uniform(-0.04, 0.06)
        up = rr.randrange(len(poly2))
        pts = []
        for q, (x, y) in enumerate(poly2):
            px, py = cx + (x - cx) * k, cy + (y - cy) * k
            pts.append((px, py, -2.42))
            pts.append((px, py, top + (rr.uniform(0.14, 0.3) if q == up else 0.0)))
        m = ('bloto2', 'bloto', 'bloto3')[rr.randrange(3)] if e < 0.55 else ('bloto', 'bloto2', 'popiol2')[rr.randrange(3)]
        hull(m, pts)

    for i in range(nx):
        for j in range(ny):
            q = [V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]]
            cx = sum(p[0] for p in q) / 4
            cy = sum(p[1] for p in q) / 4
            e = ((cx - PX) / frx) ** 2 + ((cy - PY) / fry) ** 2
            if e > 0.92 or in_puddle(cx, cy, 0.5):
                continue
            if rr.random() < 0.3:
                plate([q[0], q[1], q[2]] if (i + j) % 2 else [q[0], q[1], q[3]], e)
                plate([q[0], q[2], q[3]] if (i + j) % 2 else [q[1], q[2], q[3]], e)
            else:
                plate(q, e)
    # the last murky puddle at the lowest point, a wet dark ring, dead reed stubs, a fish skeleton
    pl = ellipse_loop(PUD[2], PUD[3], -2.2, 18, 5, 0.1, PUD[0], PUD[1])
    wet = ellipse_loop(PUD[2] + 1.4, PUD[3] + 1.2, -2.12, 18, 5, 0.1, PUD[0], PUD[1])
    strip('bloto_m', wet, pl)
    poly('woda', pl)
    for k in range(26):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(1.05, 1.35)
        x, y = PUD[0] + math.cos(a) * PUD[2] * d, PUD[1] + math.sin(a) * PUD[3] * d
        h = rr.uniform(0.7, 2.2)
        beam('trzcina' if k % 3 else 'lisc_s2', (x, y, -2.3), (x + rr.uniform(-0.4, 0.4), y + rr.uniform(-0.4, 0.4), -2.2 + h),
             0.12)
    with place((4.5, 9.0, -2.05), rz=0.6):
        box('kosc', (0, 0, 0.06), (2.6, 0.14, 0.12))
        for i in range(6):
            beam('kosc', (-0.9 + i * 0.35, 0, 0.06), (-0.75 + i * 0.35, 0.55 - i * 0.04, 0.08), 0.06)
            beam('kosc', (-0.9 + i * 0.35, 0, 0.06), (-0.75 + i * 0.35, -0.55 + i * 0.04, 0.08), 0.06)
        hull('kosc', [(1.3, sy, z) for sy in (-0.35, 0.35) for z in (0.02, 0.4)] + [(2.0, 0, 0.1)])
        hull('kosc2', [(-1.3, 0, 0.05), (-1.9, 0.6, 0.05), (-1.9, -0.6, 0.05), (-1.35, 0, 0.2)])
    # a sunken rowboat-like trough of planks half buried in the mud (old ferry for the water carriers)
    with place((9.5, 12.5, -2.3), rz=-0.4, rx=0.12):
        for sy in (-1, 1):
            hull('belki', [(x, sy * w, z) for x, w in ((-3.2, 0.3), (-2.4, 1.1), (2.4, 1.1), (3.4, 0.2))
                           for z in (0.0, 0.9)] + [(x, sy * (w - 0.15), 0.9) for x, w in ((-2.4, 1.1), (2.4, 1.1))])
        for i in range(4):
            box('deski', (-1.8 + i * 1.2, 0, 0.75), (0.25, 2.1, 0.12))
        shard((0.5, 0.3, 0.55), 0.6, 3, 'popiol')


# ---------------------------------------------------------------- palms
def palm(x, y, h, lean_a, lean, kind='dead', seed=0, z0=0.0):
    """kind: dead (grey drooping fronds + skirt + dates), burnt (charred, frond stubs), snapped (broken top)."""
    rr = random.Random(seed)
    burnt = kind == 'burnt'
    nseg = 6
    top_h = h if kind != 'snapped' else h * 0.55
    pts = []
    for i in range(nseg + 1):
        t = i / nseg
        z = z0 + t * top_h
        off = lean * (t * top_h / h) ** 1.7
        pts.append(Vector((x + math.cos(lean_a) * off, y + math.sin(lean_a) * off, z)))
    for i in range(nseg):
        r1 = 0.95 - 0.38 * i / nseg
        r2 = 0.95 - 0.38 * (i + 1) / nseg
        if burnt:
            m = 'wegiel' if i % 2 else 'wegiel2'
        else:
            m = 'pien' if i % 2 else 'pien2'
            if i == 0:
                m = 'wegiel2'      # scorched foot
        limb(m, pts[i] - Vector((0, 0, 0.4 if i == 0 else 0)), pts[i + 1], r1 * 1.08, r2 * 0.9, 5)
    # root flare
    cyl('wegiel2' if not burnt else 'wegiel', (x, y, z0 - 0.3), 1.45, 0.9, 6, 0.9)
    top = pts[-1]
    if kind == 'snapped':
        # jagged break + the fallen top lying nearby
        hull('pien', [(top.x + 0.55 * math.cos(a), top.y + 0.55 * math.sin(a), top.z + rr.uniform(0, 1.4))
                      for a in [i * 1.05 for i in range(6)]])
        fa = lean_a + rr.uniform(-0.6, 0.6)
        base = Vector((x + math.cos(fa) * 3.0, y + math.sin(fa) * 3.0, z0 + 0.6))
        tip = base + Vector((math.cos(fa) * h * 0.45, math.sin(fa) * h * 0.45, -0.1))
        limb('pien2', base, tip, 0.6, 0.55, 6)
        crown(tip, rr, 'dead', droop_ground=True)
        return
    crown(top, rr, kind)


def crown(top, rr, kind, droop_ground=False):
    burnt = kind == 'burnt'
    cyl('wegiel' if burnt else 'pien2', (top.x, top.y, top.z - 0.3), 0.75, 1.0, 6, 0.45)
    nf = 7 if not burnt else 6
    for k in range(nf):
        a = 2 * math.pi * k / nf + rr.uniform(-0.25, 0.25)
        ca, sa = math.cos(a), math.sin(a)
        if burnt:
            L = rr.uniform(1.4, 2.6)
            p1 = top + Vector((ca * L, sa * L, rr.uniform(0.2, 1.0)))
            beam('wegiel', top + Vector((0, 0, 0.3)), p1, 0.22, 0.45)
            continue
        m = 'lisc_s' if k % 2 else 'lisc_s2'
        L = rr.uniform(4.5, 6.5)
        prev = top + Vector((0, 0, 0.4))
        if droop_ground:
            path = [(0.35, 0.5), (0.7, -0.1), (1.0, -0.6)]
        else:
            path = [(0.35, 0.9), (0.75, -0.2), (1.0, -2.4)]
        for i, (u, dz) in enumerate(path):
            p = top + Vector((ca * L * u, sa * L * u, dz + rr.uniform(-0.2, 0.2)))
            w = 1.1 * (1 - 0.55 * i / len(path))
            beam(m, prev, p, 0.12, w, roll=0.0)
            prev = p
    if not burnt:
        # dead skirt of fronds hanging down the trunk + dried date clusters
        for k in range(4):
            a = 2 * math.pi * (k + 0.5) / 4 + rr.uniform(-0.2, 0.2)
            p0 = top + Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, -0.4))
            p1 = p0 + Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, -rr.uniform(3.0, 4.2)))
            beam('lisc_s2', p0, p1, 0.1, 0.8)
        for k in range(2):
            a = rr.uniform(0, 6.28)
            blob('daktyl', top + Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, -1.2)), (0.45, 0.45, 0.8), 40 + k, 8)


def fallen_palm(x, y, rz, L, burnt, seed):
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        # root plate torn out of the ash
        hull('wegiel2', [(rr.uniform(-0.5, 0.5), 1.9 * math.cos(a), 1.6 + 1.9 * math.sin(a)) for a in
                         [i * 2 * math.pi / 9 for i in range(9)]])
        for k in range(6):
            a = k * 1.05
            limb('kora', (0.2, 1.2 * math.cos(a), 1.6 + 1.2 * math.sin(a)),
                 (-rr.uniform(0.8, 1.8), 2.4 * math.cos(a), 1.6 + 2.4 * math.sin(a)), 0.18, 0.04, 4)
        nseg = 5
        for i in range(nseg):
            x0, x1 = 0.5 + i * L / nseg, 0.5 + (i + 1) * L / nseg
            z0, z1 = 1.0 - 0.12 * i, 1.0 - 0.12 * (i + 1)
            m = ('wegiel' if i % 2 else 'wegiel2') if burnt else ('pien' if i % 2 else 'pien2')
            limb(m, (x0, 0, z0), (x1, 0, z1), 0.9 - 0.06 * i, 0.82 - 0.06 * i, 6)
        tip = Vector((0.5 + L, 0, 0.4))
        if burnt:
            for k in range(4):
                a = k * 1.6
                beam('wegiel', tip, tip + Vector((1.6, 1.4 * math.cos(a), 1.0 * math.sin(a) + 0.3)), 0.2, 0.4)
        else:
            crown(tip, rr, 'dead', droop_ground=True)
    # ash heaped against it
    ash_drift((x + math.cos(rz) * L * 0.5 - math.sin(rz) * 1.3, y + math.sin(rz) * L * 0.5 + math.cos(rz) * 1.3, 0),
              L * 0.45, 1.6, 1.0, rz, seed + 5, 'popiol3')


def stump(x, y, h, seed, glow=False):
    rr = random.Random(seed)
    cyl('wegiel2', (x, y, -0.3), 1.35, 0.9, 6, 0.95)
    hull('wegiel', [(x + 0.9 * math.cos(a), y + 0.9 * math.sin(a), z) for a in [i * 1.05 for i in range(6)]
                    for z in (0.3,)] + [(x + 0.75 * math.cos(a), y + 0.75 * math.sin(a), h * rr.uniform(0.6, 1.0))
                                         for a in [i * 1.05 + 0.5 for i in range(6)]])
    if glow:
        for k in range(3):
            a = k * 2.1 + rr.uniform(-0.3, 0.3)
            hull('zar', [(x + 0.55 * math.cos(a) + rr.uniform(-0.2, 0.2), y + 0.55 * math.sin(a) + rr.uniform(-0.2, 0.2),
                          h * 0.55 + rr.uniform(-0.3, 0.3)) for _ in range(5)])
        LIGHTS.append(((x, y, h + 1.2), 90, (1.0, 0.4, 0.15)))


def palms():
    global G
    G = 'palmy'
    spec = [  # angle on the rim, height, lean, kind
        (0.15, 15, 2.6, 'dead'), (0.65, 12, 3.4, 'burnt'), (1.05, 16, 2.0, 'dead'), (1.5, 11, 1.8, 'snapped'),
        (1.95, 14, 3.0, 'dead'), (2.45, 10, 2.4, 'burnt'), (2.85, 15, 3.6, 'dead'), (3.35, 13, 2.0, 'burnt'),
        (4.35, 12, 2.6, 'dead'), (4.95, 9, 1.4, 'burnt'), (5.45, 16, 3.2, 'dead'), (5.95, 11, 2.2, 'snapped'),
    ]
    rr = random.Random(5)
    for k, (a, h, lean, kind) in enumerate(spec):
        d = rr.uniform(1.02, 1.16)
        x, y = PX + ERX * d * math.cos(a), PY + ERY * d * math.sin(a)
        palm(x, y, h, a + rr.uniform(-0.4, 0.4), lean, kind, 100 + k)
    # a second small grove north-east and a pair by the caravan
    for k, (x, y, h, lean, la, kind) in enumerate(((22, 34, 13, 2.4, 1.2, 'dead'), (27, 30, 10, 1.8, 0.2, 'burnt'),
                                                   (18, 39, 15, 3.0, 2.0, 'dead'), (40, 0, 12, 2.6, 0.5, 'burnt'),
                                                   (-24, -14, 12, 2.8, 3.8, 'dead'), (-44, 8, 11, 2.0, 2.6, 'burnt'))):
        palm(x, y, h, la, lean, kind, 200 + k)
    fallen_palm(-30.0, 10.0, 2.7, 11.0, False, 301)
    fallen_palm(14.0, -17.0, -0.35, 10.0, True, 302)
    fallen_palm(28.0, 22.0, 0.9, 9.0, True, 303)
    stump(-14.0, -14.5, 2.2, 401, glow=True)
    stump(25.5, 27.0, 1.6, 402)
    stump(-27.5, 20.0, 2.8, 403, glow=True)
    stump(9.0, 26.5, 1.4, 404)
    for k, (x, y) in enumerate(((-34, -4), (-20, 26), (31, 12), (-6, 30), (17, -24), (-48, 22))):
        thorn_bush((x, y, 0), rr.uniform(0.8, 1.2), 500 + k)


# ---------------------------------------------------------------- the well
def well():
    global G
    G = 'studnia'
    with place((31.0, 3.0, 0), rz=0.3):
        rr = random.Random(21)
        n = 11
        for course in range(3):
            for i in range(n):
                if course == 2 and i in (2, 3, 7):
                    continue
                a = 2 * math.pi * (i + 0.5 * course) / n
                rz_ = a + math.pi / 2
                hgt = 0.85 + rr.uniform(-0.08, 0.1)
                box('kamien' if (i + course) % 3 else 'kamien2', (2.75 * math.cos(a), 2.75 * math.sin(a), 0.43 + course * 0.86),
                    (1.65, 0.95, hgt), (rr.uniform(-0.04, 0.04), 0, rz_))
        box('kamien', (4.6, 1.4, 0.4), (1.6, 0.95, 0.8), (0.2, 0.1, 0.8))      # fallen top stones
        box('kamien2', (3.9, -3.6, 0.35), (1.5, 0.9, 0.7), (0, 0.3, 2.1))
        cyl('czern', (0, 0, 1.9), 2.3, 0.05, 11)                                  # the dark dry shaft
        cyl('popiol2', (0, 0, -0.1), 3.9, 0.3, 11, 3.5)                           # worn ring of ash
        # A-frame posts: one upright, one leaning with a split; the winch axle snapped in two
        for sx in (-1, 1):
            beam('belki', (sx * 3.3, -0.4, 0), (sx * 3.15, 0, 5.6), 0.45)
            beam('belki', (sx * 3.3, 0.5, 0), (sx * 3.15, 0, 5.6), 0.4)
        box('belki', (-3.15, 0, 5.75), (0.6, 0.9, 0.4))
        cyl('drewno', (-3.0, 0, 5.2), 0.38, 2.4, 6, None, (0, math.pi / 2, 0))     # stub of the axle
        hull('drewno', [(-0.6 + rr.uniform(-0.1, 0.1), 0.38 * math.cos(a), 5.2 + 0.38 * math.sin(a)) for a in
                        [i * 1.05 for i in range(6)]] + [(-0.9, 0, 5.3)])
        beam('metal', (-3.6, 0, 5.2), (-3.6, 0, 6.3), 0.12)                         # crank
        beam('metal', (-3.6, 0, 6.3), (-4.2, 0, 6.3), 0.12)
        # the broken half of the axle hanging from the rope into the shaft, the other end on the rim
        limb('drewno', (0.2, 0.4, 2.7), (2.6, 0.3, 4.4), 0.36, 0.36, 6)
        beam('lina', (0.5, 0.35, 2.9), (0.3, 0.1, 1.6), 0.09)
        beam('lina', (-1.0, 0, 5.2), (-0.8, 0.2, 2.0), 0.08)
        for k in range(3):
            beam('lina', (-0.8, 0.2, 2.0), (-0.8 + rr.uniform(-0.3, 0.3), 0.2 + rr.uniform(-0.3, 0.3), 1.6), 0.04)
        # bucket on its side and a dented one
        with place((-4.6, -2.4, 0.55), rx=math.pi / 2, rz=0.5):
            cyl('beczka', (0, 0, -0.6), 0.6, 1.2, 8, 0.72)
            cyl('obrecz', (0, 0, -0.45), 0.67, 0.18, 8)
            cyl('czern', (0, 0, 0.6), 0.6, 0.03, 8)
        beam('metal', (-5.2, -2.0, 0.4), (-4.0, -1.4, 1.0), 0.06)
        # cracked stone trough full of ash
        with place((0.5, -5.4, 0), rz=0.05):
            boxr('kamien2', -3.0, 3.0, -0.8, 0.8, 0, 0.35)
            boxr('kamien', -3.0, 3.0, -0.8, -0.5, 0.35, 1.2)
            boxr('kamien', -3.0, 0.6, 0.5, 0.8, 0.35, 1.2)
            boxr('kamien', 1.0, 3.0, 0.5, 0.8, 0.35, 1.05)
            boxr('kamien', -3.0, -2.7, -0.5, 0.5, 0.35, 1.2)
            boxr('kamien', 2.7, 3.0, -0.5, 0.5, 0.35, 1.15)
            box('kamien', (0.9, 1.4, 0.3), (0.8, 0.4, 0.6), (0.4, 0.3, 0.5))      # broken piece
            boxr('popiol3', -2.7, 2.7, -0.5, 0.5, 0.35, 0.8)
        jar((3.8, -3.0, 0), 0.75, (0, 0, 0.2), 'dzban', broken=True, seed=3)
        for k in range(5):
            shard((3.2 + rr.uniform(-1.4, 1.4), -1.8 + rr.uniform(-1.4, 1.4), 0.0), 0.35, 30 + k)
        ash_drift((-2.5, 3.6, 0), 3.2, 1.6, 0.9, 0.2, 77, 'popiol3')


# ---------------------------------------------------------------- caravan stop
def canvas_sheet(x0, x1, y0, y1, hf, nx, ny, stripes=('p_rdza', 'p_krem'), skip=()):
    """Draped striped canvas: grid of quads with heights hf(u, v); stripes along X."""
    for i in range(nx):
        for j in range(ny):
            if (i, j) in skip:
                continue
            us = (i / nx, (i + 1) / nx)
            vs = (j / ny, (j + 1) / ny)
            P = [(x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, hf(u, v)) for u, v in
                 ((us[0], vs[0]), (us[1], vs[0]), (us[1], vs[1]), (us[0], vs[1]))]
            poly(stripes[i % len(stripes)], P)
            poly(stripes[i % len(stripes)], list(reversed([(p[0], p[1], p[2] - 0.06) for p in P])))


def mudwall(x0, y0, x1, y1, h, seed, gaps=()):
    rr = random.Random(seed)
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.atan2(y1 - y0, x1 - x0)
    n = int(L / 2.2)
    for i in range(n):
        if i in gaps:
            continue
        t = (i + 0.5) / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        hh = h * rr.uniform(0.35, 1.0) if rr.random() < 0.7 else h * rr.uniform(0.1, 0.3)
        box('cegla' if i % 2 else 'cegla2', (x, y, hh / 2 - 0.2), (L / n + 0.05, 1.3, hh + 0.4), (0, 0, a))
        if rr.random() < 0.35:
            box('cegla2', (x + rr.uniform(-1.5, 1.5) - math.sin(a) * 1.6, y + math.cos(a) * 1.6 + rr.uniform(-0.6, 0.6), 0.3),
                (1.2, 0.8, 0.6), (rr.uniform(-0.3, 0.3), 0.2, rr.uniform(0, 3)))


def cart(c, rz, state, seed):
    """state: wheel_off (bed tipped onto one axle end), side (on its side), burnt (charred frame)."""
    rr = random.Random(seed)
    wood, plank = ('wegiel', 'wegiel2') if state == 'burnt' else ('belki', 'deski')
    with place(c, rz=rz):
        if state == 'side':
            M_rot = (math.pi / 2 - 0.08, 0, 0)
            with place((0, 0, 1.6), rx=M_rot[0]):
                boxr(plank, -3.4, 3.4, -1.6, 1.6, -0.15, 0.15)
                for sy in (-1, 1):
                    boxr(wood, -3.4, 3.4, sy * 1.6 - 0.15, sy * 1.6 + 0.15, 0.15, 1.3)
                boxr(wood, 3.25, 3.55, -1.6, 1.6, 0.15, 1.3)
                wheel((-1.0, -2.0, -0.9), 1.6, (math.pi / 2, 0, 0), wood, broken=2)
                wheel((-1.0, 2.0, -0.9), 1.6, (math.pi / 2, 0, 0), wood)
                beam(wood, (3.4, -0.5, -0.4), (7.5, -0.4, -0.9), 0.3)
            return
        tilt = 0.0
        if state == 'wheel_off':
            tilt = -0.28
        with place((0, 0, 1.75), rx=tilt):
            boxr(plank, -3.4, 3.4, -1.6, 1.6, -0.15, 0.15)
            if state != 'burnt':
                for sy in (-1, 1):
                    boxr(wood, -3.4, 3.4, sy * 1.6 - 0.15, sy * 1.6 + 0.15, 0.15, 1.1)
                    for i in range(5):
                        boxr(wood, -3.2 + i * 1.55, -2.95 + i * 1.55, sy * 1.6 - 0.18, sy * 1.6 + 0.18, 1.1, 1.6)
                boxr(wood, -3.55, -3.25, -1.6, 1.6, 0.15, 1.1)
            else:
                for sy in (-1, 1):
                    beam(wood, (-3.4, sy * 1.6, 0.2), (3.4, sy * 1.6, 0.2 + rr.uniform(-0.3, 0.2)), 0.3)
                for i in range(4):
                    box(plank, (-2.6 + i * 1.7, rr.uniform(-0.4, 0.4), 0.1), (1.0, 3.4 * rr.uniform(0.5, 1.0), 0.25))
                for i in range(4):
                    beam(wood, (-3.2 + i * 2.1, 1.6, 0.2), (-3.2 + i * 2.1 + rr.uniform(-0.4, 0.4), 1.6, 1.3 + rr.uniform(0, 0.6)), 0.22)
            beam(wood, (-0.6, -2.2, -0.55), (-0.6, 2.2, -0.55), 0.3)         # axle
            beam(wood, (3.4, -0.5, -0.1), (7.2, -0.6, -1.5), 0.3)            # shafts down on the ground
            beam(wood, (3.4, 0.5, -0.1), (6.4, 1.6, -1.6) if state != 'burnt' else (5.2, 0.6, -0.9), 0.3)
        if state == 'wheel_off':
            wheel((-0.6, 2.25, 1.55), 1.6, (math.pi / 2, 0, 0), wood)
            wheel((-0.4, -4.2, 0.22), 1.6, (0, 0.05, 0.3), wood, broken=3)     # lying flat beside
        elif state == 'burnt':
            wheel((-0.6, 2.25, 1.6), 1.6, (math.pi / 2, 0, 0), wood, broken=4)
            wheel((-0.6, -2.25, 1.6), 1.6, (math.pi / 2, 0, 0), wood, broken=1)


def awning_standing(c, rz):
    with place(c, rz=rz):
        W, D = 10.0, 7.0
        for sx in (-1, 1):
            beam('drewno', (sx * W / 2, -D / 2, 0), (sx * W / 2, -D / 2, 6.6), 0.4)
            beam('drewno', (sx * W / 2, D / 2, 0), (sx * W / 2 + (0.0 if sx < 0 else 0.6), D / 2, 5.4 if sx < 0 else 4.1), 0.4)
            beam('lina', (sx * W / 2, -D / 2, 6.4), (sx * (W / 2 + 2.2), -D / 2 - 2.6, 0), 0.06)
            box('belki', (sx * (W / 2 + 2.2), -D / 2 - 2.6, 0.3), (0.3, 0.3, 0.8), (0.3, 0, 0))
        beam('drewno', (-W / 2, -D / 2, 6.5), (W / 2, -D / 2, 6.5), 0.35)

        def hf(u, v):
            back = 5.3 if u < 0.5 else 5.3 - (u - 0.5) * 2.6
            z = 6.55 + (back - 6.55) * v - 0.7 * math.sin(math.pi * v) * math.sin(math.pi * u)
            return z
        canvas_sheet(-W / 2, W / 2, -D / 2, D / 2, hf, 6, 3, ('p_nieb', 'p_krem'), skip={(4, 1), (4, 2), (5, 2)})
        # torn flap hanging from the hole, and a scalloped valance on the front
        poly('p_nieb', [(W / 2 - 3.4, 0.6, 5.0), (W / 2 - 1.7, 0.6, 4.7), (W / 2 - 1.9, 0.2, 2.6), (W / 2 - 3.0, 0.0, 3.0)])
        poly('p_nieb', [(W / 2 - 3.0, 0.0, 3.0), (W / 2 - 1.9, 0.2, 2.6), (W / 2 - 1.7, 0.6, 4.7), (W / 2 - 3.4, 0.6, 5.0)])
        for i in range(6):
            x0 = -W / 2 + i * W / 6
            m = 'p_nieb' if i % 2 == 0 else 'p_krem'
            for P in ([(x0, -D / 2 - 0.05, 6.5), (x0 + W / 6, -D / 2 - 0.05, 6.5), (x0 + W / 12, -D / 2 - 0.05, 5.6)],):
                poly(m, P)
                poly(m, list(reversed(P)))
        # under it: a low trader's bench, jars, a rolled rug
        boxr('deski', -4.0, 1.0, 1.8, 3.0, 1.0, 1.25)
        for x in (-3.6, 0.6):
            boxr('belki', x - 0.15, x + 0.15, 1.9, 2.9, 0, 1.0)
        for k, x in enumerate((-3.2, -2.0, -0.8)):
            jar((x, 2.4, 1.25), 0.42, (0, 0, k), 'dzban2' if k % 2 else 'dzban', seed=50 + k)
        jar((0.4, 2.4, 1.25), 0.42, (1.4, 0, 0.3), 'dzban', seed=54)
        cyl('dywan', (-1.0, -0.5, 0.45), 0.45, 4.0, 6, None, (0, math.pi / 2, 0.3))
        cyl('dywan2', (-1.02, -0.5, 0.45), 0.47, 0.25, 6, None, (0, math.pi / 2, 0.3))
        cyl('dywan2', (2.65, 0.6, 0.45), 0.47, 0.25, 6, None, (0, math.pi / 2, 0.3))


def awning_collapsed(c, rz):
    with place(c, rz=rz):
        W, D = 11.0, 8.0
        # poles: two still standing crooked, two fallen flat
        beam('drewno', (-W / 2, -D / 2, 0), (-W / 2 + 0.6, -D / 2 + 0.3, 5.8), 0.4)
        beam('drewno', (-W / 2, D / 2, 0), (-W / 2 + 0.3, D / 2 - 0.2, 4.6), 0.4)
        beam('drewno', (W / 2 - 1.0, -D / 2 - 0.5, 0.2), (W / 2 + 4.5, -D / 2 - 2.0, 0.2), 0.4)
        beam('drewno', (W / 2 - 0.5, D / 2, 0.2), (W / 2 + 5.2, D / 2 + 1.0, 0.2), 0.4)
        # cargo under the canvas gives it lumps
        crate((-1.0, 0.5, 1.1), 2.2, 0.3)
        crate((2.2, -1.5, 0.9), 1.8, -0.2)

        def hf(u, v):
            z = 0.15 + 5.6 * max(0.0, 1 - u * 1.9) * (0.7 + 0.3 * (1 - v))
            z = max(z, 2.25 * math.exp(-(((u - 0.44) / 0.15) ** 2 + ((v - 0.56) / 0.18) ** 2)))
            z = max(z, 1.85 * math.exp(-(((u - 0.72) / 0.13) ** 2 + ((v - 0.31) / 0.15) ** 2)))
            return z + 0.2 * math.sin(v * 9 + u * 4)
        canvas_sheet(-W / 2 + 0.4, W / 2 + 1.5, -D / 2, D / 2, hf, 8, 5, ('p_rdza', 'p_krem'))
        ash_drift((W / 2, 0, 0), 3.0, 4.6, 0.9, 1.57, 88, 'popiol3')
        for k in range(4):
            beam('lina', (-W / 2 + 0.6, -D / 2 + 0.3, 5.6), (-W / 2 - 2.5 + k * 0.3, -D / 2 - 3 + k * 2.2, 0), 0.05)


def caravan():
    global G
    G = 'karawana'
    # mud-brick walls of the stop: east and south arms, broken
    mudwall(62.0, -46.0, 62.0, -6.0, 4.0, 1, gaps=(6, 7))
    mudwall(26.0, -48.0, 62.0, -48.0, 3.6, 2, gaps=(3, 4, 5, 11))
    mudwall(26.0, -48.0, 24.0, -38.0, 2.6, 3)
    mudwall(62.0, -6.0, 55.0, -2.0, 3.0, 4)
    awning_standing((45.0, -14.0, 0), 0.1)
    awning_collapsed((48.0, -34.0, 0), -0.2)
    cart((33.5, -27.0, 0), 0.55, 'wheel_off', 1)
    cart((28.0, -41.0, 0), -0.3, 'side', 2)
    cart((55.0, -22.0, 0), 1.75, 'burnt', 3)
    # hitching rail: posts, one rail broken
    for k, x in enumerate((30.0, 34.0, 38.0, 42.0)):
        beam('belki', (x, -6.5, -0.3), (x + (0.6 if k == 3 else 0), -6.5, 3.2 if k != 3 else 2.4), 0.45)
    beam('drewno', (30.0, -6.5, 2.8), (38.0, -6.5, 2.8), 0.3)
    beam('drewno', (38.0, -6.5, 2.8), (41.6, -7.8, 0.2), 0.3)
    # cold fire ring with charcoal and a faint glow
    with place((40.0, -24.0, 0)):
        for k in range(9):
            a = 2 * math.pi * k / 9
            rock('kamien2' if k % 2 else 'kamien', (1.8 * math.cos(a), 1.8 * math.sin(a), 0.2), (0.55, 0.45, 0.45), 600 + k, 8)
        for k in range(5):
            a = k * 1.3
            beam('wegiel', (0.9 * math.cos(a), 0.9 * math.sin(a), 0.2), (-0.6 * math.cos(a), -0.6 * math.sin(a), 0.5), 0.3)
        cyl('wegiel2', (0, 0, -0.1), 1.3, 0.3, 7, 1.1)
        hull('zar', [(0.3, 0.2, 0.15), (-0.3, 0.3, 0.15), (0.0, -0.4, 0.15), (0.1, 0.0, 0.42)])
        LIGHTS.append(((40.0, -24.0, 1.5), 60, (1.0, 0.4, 0.15)))
        beam('metal', (-1.8, 0, 0), (-0.2, 0, 2.6), 0.12)
        beam('metal', (1.8, 0, 0), (0.2, 0, 2.6), 0.12)
        cyl('metal', (0.6, 1.6, 0.0), 0.8, 0.9, 8, 0.6, (0.5, 0.3, 0))     # tipped cooking pot
    # way-post at the trail into the stop, board carved with an invented "water here" sign
    with place((22.0, -50.0, 0), rz=0.2):
        beam('belki', (0, 0, -0.3), (0.2, 0, 6.2), 0.5)
        with place((1.4, 0, 4.8), ry=0.12):
            boxr('deski', -1.4, 1.6, -0.15, 0.15, -0.6, 0.6)
            hull('deski', [(1.6, sy, z) for sy in (-0.15, 0.15) for z in (-0.6, 0.6)] + [(2.4, 0, 0), (2.4, 0.1, 0)])
            for k in range(3):
                beam('rzezba', (-1.0 + k * 0.8, -0.18, 0.25), (-0.6 + k * 0.8, -0.18, -0.25), 0.08, 0.1)
            cyl('rzezba', (1.3, -0.17, 0.0), 0.28, 0.04, 6, None, (math.pi / 2, 0, 0))
        skull((0.2, 0, 6.3), 0.45, 0.0, True, 9, tilt=-1.2)
    # scattered cargo
    rr = random.Random(31)
    for k, (x, y, s, rz) in enumerate(((38.5, -11.0, 2.2, 0.2), (40.5, -11.6, 1.8, 0.9), (39.4, -11.2, 1.6, 0.4),
                                       (52.0, -16.0, 2.0, 0.5), (31.0, -33.0, 2.4, 0.1), (36.0, -38.0, 1.8, 1.2),
                                       (57.0, -42.0, 2.2, 0.3), (59.0, -40.0, 1.6, 0.8), (44.0, -42.0, 2.0, 2.0),
                                       (26.0, -22.0, 1.8, 0.6))):
        z = s / 2 if k != 2 else 2.2 + 0.8
        crate((x, y, z), s, rz)
    crate((30.0, -36.0, 0.7), 1.8, rot=(0.0, 1.0, 0.4))            # crate tipped on an edge
    for k, (x, y) in enumerate(((42.0, -8.6), (43.2, -9.4), (44.6, -8.8), (35.0, -20.5), (50.5, -25.0), (58.0, -30.0),
                                (52.0, -10.0), (27.0, -30.0))):
        jar((x, y, 0), rr.uniform(0.6, 0.85), (0, 0, rr.uniform(0, 6)), 'dzban' if k % 2 else 'dzban2', seed=70 + k)
    for k, (x, y) in enumerate(((36.4, -20.0), (47.0, -27.0), (55.0, -36.0), (33.0, -14.0), (25.0, -33.0))):
        jar((x, y, 0), 0.75, (0, 0, rr.uniform(0, 6)), 'dzban', broken=True, seed=80 + k)
        for j in range(4):
            shard((x + rr.uniform(-1.6, 1.6), y + rr.uniform(-1.6, 1.6), 0.0), 0.35, 90 + k * 5 + j,
                  'dzban2' if j % 2 else 'dzban')
    for k, (x, y, rx) in enumerate(((49.0, -9.0, 0), (50.6, -8.4, 0), (33.0, -42.0, 1.4), (53.0, -40.0, 1.3))):
        sack((x, y, 0), 1.0, (rx, 0, rr.uniform(0, 3)), 110 + k)
    barrel((47.6, -20.0, 0), 2.6, 1.0)
    barrel((24.5, -26.0, 1.0), 2.6, 1.0, (math.pi / 2, 0, 0.7))
    for k, (x, y, L, W, rz) in enumerate(((34.0, -24.0, 5.0, 2.0, 0.5), (58.0, -30.0, 3.5, 2.5, 1.6), (27.5, -44.5, 4.0, 2.0, 0.2),
                                          (44.0, -46.0, 6.0, 2.0, 0.0))):
        ash_drift((x, y, 0), L, W, 1.1, rz, 120 + k, 'popiol3' if k % 2 else 'popiol')


# ---------------------------------------------------------------- shrine-gate ruins
def glyph_column(x, y0, z0, n, face_y, seed):
    """Invented water-glyphs carved on a face pointing -Y: waves, ring-with-drop, frond chevrons."""
    rr = random.Random(seed)
    for k in range(n):
        z = z0 + k * 1.5
        kind = (k + seed) % 3
        yy = face_y - 0.06
        if kind == 0:
            for j in range(3):
                for i in range(3):
                    xa = x - 0.75 + i * 0.5
                    beam('rzezba', (xa, yy, z + j * 0.3), (xa + 0.25, yy, z + j * 0.3 + 0.18), 0.1, 0.1)
                    beam('rzezba', (xa + 0.25, yy, z + j * 0.3 + 0.18), (xa + 0.5, yy, z + j * 0.3), 0.1, 0.1)
        elif kind == 1:
            for i in range(8):
                a0, a1 = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
                beam('rzezba', (x + 0.5 * math.cos(a0), yy, z + 0.5 + 0.5 * math.sin(a0)),
                     (x + 0.5 * math.cos(a1), yy, z + 0.5 + 0.5 * math.sin(a1)), 0.12, 0.1)
            hull('kafel', [(x + dx, yy - 0.05, z + 0.5 + dz) for dx, dz in ((0, 0.3), (-0.18, -0.05), (0.18, -0.05), (0, -0.25))]
                 + [(x, yy + 0.08, z + 0.5)])
        else:
            beam('rzezba', (x, yy, z), (x, yy, z + 1.1), 0.12, 0.1)
            for j in range(3):
                for sx in (-1, 1):
                    beam('rzezba', (x, yy, z + 0.3 + j * 0.3), (x + sx * 0.55, yy, z + 0.05 + j * 0.3), 0.1, 0.1)


def drum(c, r, h, rot, m='piaskowiec'):
    cyl(m, c, r, h, 8, r * 0.97, rot)


def ruins():
    global G
    G = 'ruiny'
    with place((-37.0, 35.0, -1.2), rz=-0.55), scaled(1.3):
        rr = random.Random(41)
        # buried platform and steps (sunken, tilted slabs)
        for i in range(6):
            for j in range(3):
                if (i, j) in ((5, 2), (0, 0)):
                    continue
                box('piaskowiec2' if (i + j) % 2 else 'piaskowiec', (-9.0 + i * 3.6, 1.5 + j * 3.2, 0.7),
                    (3.5, 3.1, 1.0), (rr.uniform(-0.06, 0.06), rr.uniform(-0.06, 0.06), rr.uniform(-0.03, 0.03)))
        for k in range(3):
            w = 16 - k * 0.0
            boxr('piaskowiec' if k % 2 else 'piaskowiec2', -w / 2 + rr.uniform(0, 1.5), w / 2 - rr.uniform(0, 2.5),
                 -1.6 - k * 1.3, -0.3 - k * 1.3, 0.0, 1.2 - k * 0.45)
        # left pillar: full height, carved
        P = 5.5
        boxr('piaskowiec2', -P - 1.9, -P + 1.9, -0.4, 3.4, 0.8, 2.4)
        for k in range(5):
            hz = 2.4 + k * 2.6
            hull('piaskowiec' if k % 2 else 'piaskowiec2',
                 [(-P + sx * (1.45 if abs(sx) > 0 else 0), 1.5 + sy * 1.45, hz + dz)
                  for sx, sy in ((-1, -0.7), (-0.7, -1), (0.7, -1), (1, -0.7), (1, 0.7), (0.7, 1), (-0.7, 1), (-1, 0.7))
                  for dz in (0.05, 2.6)])
        boxr('piaskowiec2', -P - 2.1, -P + 2.1, -0.6, 3.6, 15.4, 16.6)       # capital
        boxr('piaskowiec', -P - 1.7, -P + 1.7, -0.2, 3.2, 16.6, 17.3)
        boxr('kafel', -P - 1.5, -P + 1.5, -0.03, 0.05, 13.6, 14.4)            # faded glazed tile band
        for i in range(5):
            boxr('kafel2', -P - 1.3 + i * 0.62, -P - 1.0 + i * 0.62, -0.08, 0.0, 13.75, 14.25)
        glyph_column(-P, 0, 3.2, 7, 0.05, 1)
        # right pillar: snapped at 7.5 with a jagged top
        P2 = 5.5
        boxr('piaskowiec2', P2 - 1.9, P2 + 1.9, -0.4, 3.4, 0.8, 2.4)
        for k in range(2):
            hz = 2.4 + k * 2.6
            hull('piaskowiec' if k % 2 else 'piaskowiec2',
                 [(P2 + sx * 1.45, 1.5 + sy * 1.45, hz + dz)
                  for sx, sy in ((-1, -0.7), (-0.7, -1), (0.7, -1), (1, -0.7), (1, 0.7), (0.7, 1), (-0.7, 1), (-1, 0.7))
                  for dz in (0.05, 2.6)])
        hull('piaskowiec', [(P2 + sx * 1.45, 1.5 + sy * 1.45, 7.6 + (rr.uniform(0, 1.6) if sx + sy > 0 else rr.uniform(-0.2, 0.4)))
                            for sx, sy in ((-1, -0.7), (-0.7, -1), (0.7, -1), (1, -0.7), (1, 0.7), (0.7, 1), (-0.7, 1), (-1, 0.7))]
             + [(P2 + sx * 1.45, 1.5 + sy * 1.45, 7.4) for sx, sy in ((-1, -0.7), (0.7, -1), (1, 0.7), (-0.7, 1))])
        glyph_column(P2, 0, 3.2, 2, 0.05, 2)
        # its fallen drums and capital rolled forward
        drum((P2 + 2.5, -4.5, 1.45), 1.45, 2.5, (math.pi / 2, 0, 0.4))
        drum((P2 + 6.0, -6.8, 1.45), 1.45, 2.5, (math.pi / 2, 0, 1.1), 'piaskowiec2')
        box('piaskowiec2', (P2 + 4.0, 3.5, 1.3), (4.2, 4.2, 1.2), (0.2, 0.1, 0.5))
        # the lintel: one end on the ground on the left side of the right pillar, the other on the stump
        a = Vector((-1.5, 1.2, 0.9))
        b_ = Vector((P2 + 1.0, 1.2, 8.6))
        beam('piaskowiec', a, b_, 2.6, 2.4)
        d = (b_ - a).normalized()
        up = Vector((-d.z, 0, d.x))
        # invented carving on the lintel: spring-emblem (ring with three wavy rays) + wave bands
        mid = a + d * 6.5 + Vector((0, -1.36, 0))
        for i in range(8):
            a0, a1 = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
            beam('rzezba', mid + d * 0.7 * math.cos(a0) + up * 0.7 * math.sin(a0),
                 mid + d * 0.7 * math.cos(a1) + up * 0.7 * math.sin(a1), 0.14, 0.14)
        hull('kafel', [mid + Vector((0, -0.08, 0)) + d * dx + up * dz for dx, dz in ((0, 0.35), (-0.3, 0), (0.3, 0), (0, -0.35))]
             + [mid + Vector((0, 0.12, 0))])
        for k in (-1, 0, 1):
            p0 = mid + d * (k * 0.45) - up * 0.8
            beam('rzezba', p0, p0 + d * 0.2 - up * 0.3, 0.12, 0.12)
            beam('rzezba', p0 + d * 0.2 - up * 0.3, p0 - up * 0.6, 0.12, 0.12)
        for t in (1.8, 9.6):
            p0 = a + d * t + Vector((0, -1.36, 0)) - up * 0.35
            for i in range(4):
                beam('rzezba', p0 + d * (i * 0.6), p0 + d * (i * 0.6 + 0.3) + up * 0.35, 0.1, 0.1)
                beam('rzezba', p0 + d * (i * 0.6 + 0.3) + up * 0.35, p0 + d * (i * 0.6 + 0.6), 0.1, 0.1)
        # low side walls, broken courses
        for sx in (-1, 1):
            for i in range(5):
                hh = (5 - i) * rr.uniform(0.5, 0.9) + 0.4
                box('piaskowiec2' if i % 2 else 'piaskowiec', (sx * (8.8 + i * 2.6), 1.6 + rr.uniform(-0.2, 0.2), 0.8 + hh / 2),
                    (2.5, 2.0, hh), (0, 0, rr.uniform(-0.05, 0.05)))
        # cracked fountain bowl in front, ash-filled, with a broken spout jar on a pedestal
        with place((0.0, -8.0, 0.5)):
            n = 8
            for i in range(n):
                if i == 5:
                    continue
                a0 = 2 * math.pi * i / n
                box('piaskowiec', (3.0 * math.cos(a0 + 0.39), 3.0 * math.sin(a0 + 0.39), 0.9), (2.4, 0.6, 1.4), (0, 0, a0 + 0.39 + math.pi / 2))
            box('piaskowiec2', (3.6 * math.cos(5 * 0.785 + 0.39), 3.6 * math.sin(5 * 0.785 + 0.39), 0.4), (2.2, 0.6, 1.1),
                (1.2, 0, 5 * 0.785 + 0.39 + math.pi / 2))
            cyl('popiol3', (0, 0, 0.2), 2.8, 0.9, 8)
            cyl('piaskowiec2', (0, 0, 0.8), 0.7, 2.2, 6, 0.55)
            jar((0, 0, 3.0), 0.7, (0, 0, 0.3), 'piaskowiec', broken=True, seed=7)
        # half-buried stone guardian head (invented: horned, closed eyes, wave-beard)
        with place((-10.5, -6.5, 0.6), rz=0.5, rx=0.25):
            hull('piaskowiec', [(x, y, z) for x, y, z in ((-2.0, -1.8, 0), (2.0, -1.8, 0), (-2.0, 1.8, 0), (2.0, 1.8, 0),
                                                         (-1.8, -1.9, 3.0), (1.8, -1.9, 3.0), (-1.6, 1.5, 3.6), (1.6, 1.5, 3.6),
                                                         (0, -2.5, 1.6))])
            for sx in (-1, 1):
                boxr('rzezba', sx * 0.35 + (-0.55 if sx > 0 else -0.25), sx * 0.35 + (0.25 if sx > 0 else 0.55), -2.0, -1.85, 2.15, 2.35)
                limb('piaskowiec2', (sx * 1.5, 0.0, 3.3), (sx * 2.8, 0.4, 4.6), 0.55, 0.25, 5)
                limb('piaskowiec2', (sx * 2.8, 0.4, 4.6), (sx * 2.6, 1.2, 5.6), 0.25, 0.0, 4)
            for k in range(3):
                beam('rzezba', (-0.9 + k * 0.6, -2.08, 1.2), (-0.6 + k * 0.6, -2.08, 0.8), 0.1, 0.1)
                beam('rzezba', (-0.6 + k * 0.6, -2.08, 0.8), (-0.3 + k * 0.6, -2.08, 1.2), 0.1, 0.1)
            boxr('kafel', -0.35, 0.35, -1.98, -1.88, 2.9, 3.3)
        # scattered blocks
        for k in range(9):
            x = rr.uniform(-16, 16)
            y = rr.uniform(-12, 8)
            if abs(x) < 4 and -11 < y < -5:
                continue
            box('piaskowiec' if k % 2 else 'piaskowiec2', (x, y, 0.9), (rr.uniform(1.2, 2.4), rr.uniform(1.0, 1.8), rr.uniform(0.8, 1.4)),
                (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3)))
        # ash burying the back and the right side
        ash_drift((2.0, 9.5, 0.6), 14.0, 4.5, 3.0, 0.0, 61, 'popiol')
        ash_drift((12.5, 1.0, 0.6), 5.0, 4.0, 2.2, 1.4, 62, 'popiol3')
        ash_drift((-12.0, 4.0, 0.6), 4.5, 3.5, 1.8, 1.2, 63, 'popiol3')


# ---------------------------------------------------------------- dunes, bones, nests, rocks
def dunes():
    global G
    G = 'wydmy'
    spec = [(-52, 44, 14, 7, 5.5, 0.3), (-58, 22, 9, 6, 4.2, 1.4), (-60, -6, 10, 6, 4.0, 1.7), (-56, -30, 9, 5, 3.4, 1.2),
            (-20, 54, 14, 6, 4.5, 0.1), (8, 56, 12, 5, 3.8, -0.1), (40, 52, 13, 6, 4.6, 0.2), (58, 34, 9, 6, 4.0, 1.9),
            (60, 12, 7, 4, 2.8, 1.5), (-36, -52, 10, 4, 2.6, 0.2), (2, -56, 8, 3.5, 1.8, -0.1), (-6, 44, 5, 3, 1.6, 0.4)]
    for k, (x, y, L, W, h, rz) in enumerate(spec):
        ash_drift((x, y, 0), L, W, h, rz, 700 + k, 'popiol' if k % 3 else 'popiol2')
        ash_drift((x + math.cos(rz + 0.5) * L * 0.6, y + math.sin(rz + 0.5) * L * 0.6, 0), L * 0.5, W * 0.6, h * 0.55, rz + 0.3,
                  720 + k, 'popiol3')


def bones():
    global G
    G = 'kosci'
    # the great beast skeleton on the open south sand
    with place((-24.0, -32.0, 0), rz=0.35):
        pts = [Vector((-10 + i * 1.5, 0.8 * math.sin(i * 0.45), 1.2 + 0.9 * math.sin(i * 0.28) - (0.0 if i < 11 else (i - 11) * 0.5)))
               for i in range(14)]
        for i, p in enumerate(pts):
            box('kosc' if i % 2 else 'kosc2', p, (1.0, 0.9, 0.9), (0, 0.2, 0.1 * i))
            box('kosc2', p + Vector((0, 0, 0.7)), (0.25, 0.3, 0.9), (0, -0.3, 0))
        for i in range(2, 10):
            p = pts[i]
            span = 3.6 - abs(i - 5.5) * 0.35
            for sy in (-1, 1):
                if (i, sy) in ((4, -1), (8, 1), (9, -1)):
                    continue
                q1 = p + Vector((0.2, sy * span * 0.55, 0.9))
                q2 = p + Vector((0.35, sy * span, -0.2))
                q3 = p + Vector((0.4, sy * span * 0.9, -p.z - 0.1))
                beam('kosc', p, q1, 0.32, 0.4)
                beam('kosc', q1, q2, 0.3, 0.36)
                beam('kosc2', q2, q3, 0.26, 0.3)
        skull((pts[-1].x + 2.2, pts[-1].y + 0.4, 0.0), 2.0, -1.45, True, 1, tilt=0.12)
        for k, (x, y, rz) in enumerate(((-4, -5, 0.4), (2, 5.5, 1.3), (-9, 5, 2.2), (6, -5.5, 0.8))):
            limb('kosc', (x, y, 0.35), (x + 3.4 * math.cos(rz), y + 3.4 * math.sin(rz), 0.35), 0.35, 0.3, 5)
            blob('kosc2', (x, y, 0.4), (0.6, 0.6, 0.5), 10 + k, 8)
            blob('kosc2', (x + 3.5 * math.cos(rz), y + 3.5 * math.sin(rz), 0.4), (0.55, 0.55, 0.45), 20 + k, 8)
        ash_drift((-3, -2.5, 0), 6.0, 2.0, 1.0, 0.1, 31, 'popiol3')
    # bleached skulls scattered on the sand
    for k, (x, y, s, rz) in enumerate(((-4, -26, 1.0, 0.5), (8, -40, 1.2, 2.1), (-44, -16, 1.0, 4.0), (-52, 6, 0.9, 1.0),
                                       (36, 42, 1.1, 3.0), (18, 48, 0.9, 5.0), (-30, 52, 1.0, 2.5), (-12, 22, 0.8, 0.2),
                                       (54, -2, 0.9, 1.4), (-58, -44, 1.1, 0.8))):
        skull((x, y, 0.0), s, rz, k % 3 != 2, 50 + k, tilt=0.15)
    # a pack-beast skeleton by the caravan (fallen with its load)
    with place((19.0, -36.0, 0), rz=-0.7):
        for i in range(8):
            box('kosc', (-3 + i * 0.8, 0, 0.6), (0.6, 0.55, 0.5))
        for i in range(1, 6):
            for sy in (-1, 1):
                beam('kosc', (-3 + i * 0.8, 0, 0.6), (-3 + i * 0.8 + 0.1, sy * 1.4, 0.9), 0.22)
                beam('kosc2', (-3 + i * 0.8 + 0.1, sy * 1.4, 0.9), (-3 + i * 0.8 + 0.2, sy * 1.6, 0.05), 0.2)
        skull((4.2, 0.2, 0.0), 0.75, -1.4, False, 60)
        sack((-1.0, 2.4, 0), 0.9, (1.3, 0, 0.4), 61)
        jar((0.6, -2.5, 0), 0.6, (1.45, 0, 0.6), 'dzban', seed=62)


def nest(c, s, seed, slab=False):
    rr = random.Random(seed)
    x, y, z = c
    hull('kopiec', [(x + s * 2.6 * math.cos(a) * rr.uniform(0.85, 1.1), y + s * 2.6 * math.sin(a) * rr.uniform(0.85, 1.1), -0.2)
                    for a in [i * 2 * math.pi / 9 for i in range(9)]] +
         [(x + s * 1.25 * math.cos(a), y + s * 1.25 * math.sin(a), s * rr.uniform(0.85, 1.15)) for a in
          [i * 2 * math.pi / 7 for i in range(7)]])
    cyl('czern', (x, y, s * 0.95), s * 0.82, 0.12, 7)
    for k in range(6):
        a = rr.uniform(0, 6.28)
        d = s * rr.uniform(2.6, 3.6)
        rock('kamien2' if k % 2 else 'popiol2', (x + d * math.cos(a), y + d * math.sin(a), 0.1), (0.4 * s, 0.35 * s, 0.3 * s), seed * 10 + k, 7)
    if slab:
        box('bazalt2', (x + s * 0.5, y + s * 0.6, s * 1.4), (3.2 * s, 2.6 * s, 0.5 * s), (0.45, 0.2, rr.uniform(0, 3)))
    if rr.random() < 0.6:     # empty beetle husk
        blob('pancerz', (x + s * 2.4, y - s * 1.0, 0.35 * s), (0.9 * s, 0.55 * s, 0.38 * s), seed + 3, 8, (0, 0, rr.uniform(0, 3)))
        box('pancerz', (x + s * 2.4, y - s * 1.0, 0.55 * s), (0.08, 1.05 * s, 0.1), (0, 0, rr.uniform(0, 3)))


def nests():
    global G
    G = 'gniazda'
    for k, (x, y, s, slab) in enumerate((
            (34, 38, 1.2, True), (40, 33, 0.9, False), (44, 40, 1.0, False), (31, 45, 0.8, False), (48, 30, 1.1, True),
            (-50, -38, 1.1, True), (-44, -44, 0.9, False), (-55, -48, 0.8, False), (-40, -36, 0.8, False),
            (6, -34, 1.0, True), (14, -45, 0.8, False), (-52, 30, 1.0, False))):
        nest((x, y, 0), s, 900 + k, slab)


def rocks():
    global G
    G = 'skaly'
    rr = random.Random(77)
    for k, (x, y, s) in enumerate(((-46, -20, 3.2), (-42, 18, 2.4), (52, 22, 2.8), (12, 32, 2.0), (-14, -48, 2.6),
                                   (20, -52, 2.2), (-62, -18, 3.6), (-30, -8, 1.6), (46, -2, 1.8), (-8, 46, 2.0),
                                   (-62, 36, 3.0), (30, 54, 2.6))):
        rock('bazalt' if k % 2 else 'bazalt2', (x, y, s * 0.3), (s * 1.3, s, s * rr.uniform(0.9, 1.6)), 1000 + k, 11, flat=0.3)
        for j in range(2):
            a = rr.uniform(0, 6.28)
            rock('bazalt2', (x + math.cos(a) * s * 1.8, y + math.sin(a) * s * 1.8, 0.2), (s * 0.4, s * 0.35, s * 0.4), 1100 + k * 3 + j, 8)
    # tall basalt fang near the ruins (silhouette landmark)
    rock('bazalt', (-58.0, 50.0, 4.0), (4.0, 3.5, 13.0), 1200, 12, flat=0.3)
    rock('bazalt2', (-53.0, 53.0, 2.0), (2.6, 2.4, 7.0), 1201, 10, flat=0.3)


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    # ground with an elliptic hole for the basin
    n = 40
    hole = ellipse_loop(ERX, ERY, 0.0, n, 1, 0.04)
    sq = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 900 / max(abs(math.cos(a)), abs(math.sin(a)))
        sq.append((PX + k * math.cos(a), PY + k * math.sin(a), 0.0))
    strip('c_ash', sq, hole)
    # surrounding ash dunes, basalt crags
    k = 0
    while k < 40:
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(85, 220)
        x, y = math.cos(a) * d * 1.1, math.sin(a) * d
        if y < -60 and abs(x - 18) < 30:
            continue
        ash_drift((x, y, 0), rr.uniform(25, 50), rr.uniform(9, 16), rr.uniform(3, 7), rr.uniform(0, 3), 3000 + k,
                  'c_ash2' if k % 2 else 'c_ash3')
        k += 1
    k = 0
    while k < 18:
        a = rr.uniform(0.2, math.pi - 0.2)
        d = rr.uniform(110, 260)
        x, y = math.cos(a) * d * 1.3, math.sin(a) * d
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, 2), (rr.uniform(8, 16), rr.uniform(6, 12), rr.uniform(6, 15)), 3100 + k, 11, flat=0.3)
        k += 1
    for k in range(14):  # dead charred trees in the distance
        a = rr.uniform(0, 6.28)
        d = rr.uniform(80, 160)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -60 and abs(x - 18) < 30:
            continue
        limb('c_dead', (x, y, -0.5), (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), 9), 0.8, 0.3, 5)
        for j in range(3):
            aa = rr.uniform(0, 6.28)
            limb('c_dead', (x, y, 5 + j * 1.5), (x + 3 * math.cos(aa), y + 3 * math.sin(aa), 8 + j * 1.5), 0.3, 0.05, 4)
    # far ash ridges (low cones) and the volcano to the north with lava streaks and a dark smoke plume
    for k in range(14):
        x = -1500 + k * 230 + rr.uniform(-60, 60)
        y = 1250 + rr.uniform(-150, 150)
        h = rr.uniform(90, 200)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(180, 260), h, 6, 0.0, (0, 0, rr.uniform(0, 3)))
    VX, VY = -260.0, 1700.0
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
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, 0), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(-12.0, -2.0, 2.3), (-6.0, -30.0, 0.5)]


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
    name = ('oaza_' if g != 'ctx' else 'ctx_') + g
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
        ((26.0, -84.0, 18.0), (-2.0, 8.0, 2.0), 21, 'PERSP'),         # (1) approach along the caravan trail
        ((-78.0, -98.0, 78.0), (4.0, 2.0, 0.0), 24, 'PERSP'),        # (2) 3/4 game camera
        ((2.0, -23.0, 5.6), (-34.0, 33.0, 7.0), 20, 'PERSP'),        # (3) player eye on the south rim, towards the shrine-gate
        ((2.0, 0.0, 300.0), (2.0, 0.0001, 0.0), 0, 'ORTHO'),          # (4) top-down footprint
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 215.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pond()
    palms()
    well()
    caravan()
    ruins()
    dunes()
    bones()
    nests()
    rocks()
    sc = bpy.context.scene
    model = bpy.data.collections.new('martwa_oaza')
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
