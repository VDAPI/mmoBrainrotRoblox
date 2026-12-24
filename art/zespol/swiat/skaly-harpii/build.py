"""Skały Harpii (swiat.skaly-harpii): the harpy nesting rocks of Lodowe Szczyty (lvl 70-100), v02.

A cluster of tall stepped snowy rock spires (up to ~46 studs) around a raised central plateau (top 14.6 studs above the
base, ~46 x 36 studs of open snow). Big harpy nests woven from branches, bones and torn cloth sit on the spire tops,
on narrow ledges, on the plateau (the matriarch's nest with three giant eggs and a stolen banner) and on the base;
inside: giant eggs and stolen shiny trinkets (gold goblets, coin heaps, a crown, silver plates, gems). Feathers
everywhere, icicles under every ledge, a natural rock arch with a nest between two back spires, a frozen waterfall
falling into an iced-over pool, prey skeletons and bone piles (bones only, no blood) and a winding ramp path with
bone stakes and rag strips that climbs from the base along the plateau's front and right side up onto the plateau.
Wide open snowy floor at the base (front, -Y) and on the plateau for the harpy packs that dive from the spires.

v02 (2026-12-24, after the critics): the plateau and the ramp are bedded rock: the same beds run through both, each of
separate cracked blocks, hard beds standing out over thin eaten-back ones, snow drifted on the ledges; the way up is one
closed flight of worn rock steps with trodden snow; the frozen fall hangs on its own cliff; snow lies on the rocks' own
facets, no lids; woven nests with speckled eggs, feathers and the harpies' loot. Shared pieces: ../skalnik.py.

Units: 1 Blender unit = 1 stud. Origin = centre of the base floor (ground level z = 0). The approach / ramp foot faces
-Y (Blender) = -Z in the game. Blender Z up, the GLB is Y up.
Separate objects, one per element (harpie_<element>), each with its own material slots, object origin = bottom
centre; plus the 1-stud marker cube `world_harpy_rocks_01__ref` at the scene origin.

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 24] [--threads 1] [--shots 1234] [--pct 100]

Writes <ver>.glb, <ver>_{1,2,3}.png (+ <ver>_4.png top-down plan for the montage); montage.py builds the montage.
Ground, road, far peaks, pines, the harpy silhouettes in the sky and the 5-stud figures are render-only.
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from skalnik import Kit  # noqa: E402

VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # rock: warm grey (as Lodowa Straznica), three tones so the stacked tiers read
    'skala': '#6A6560', 'skala2': '#56524E', 'skala3': '#7E7872', 'skala_c': '#433F3C',
    'snieg': '#E4EAF1', 'sciezka': '#A9B0BA', 'lod': '#A9D6EA', 'lod2': '#6EA7C4', 'lod_blask': '#7FE8FF',
    # nests: branches, twigs, straw lining
    'galaz': '#4E3C2C', 'galaz2': '#6E5438', 'galaz3': '#3A2E24', 'slomka': '#9C8458', 'slomka2': '#B89E6C', 'rysa': '#24211F',
    # bones, horn, eggs
    'kosc': '#DCD0B4', 'kosc2': '#B8AA8C', 'rog': '#5E5246', 'oczodol': '#18161A', 'jajo': '#A9BCC0', 'jajo_c': '#3E5560', 'jajo_w': '#232C32',
    # feathers (harpy slate blue-grey, pale down, brown)
    'pioro': '#4C536A', 'pioro2': '#D6D0C6', 'pioro3': '#7A6652',
    # torn cloth (stolen), the stolen teal banner of the Straznica
    'szmata_r': '#8E3A34', 'szmata_n': '#3A5276', 'szmata_b': '#CFC3A6', 'sztandar': '#1A4E58', 'herb': '#ECE8DC',
    # stolen trinkets
    'zloto': '#D2A64A', 'srebro': '#C0C4CC', 'klejnot': '#D2344E', 'klejnot2': '#2EC48A',
    # hunters' leftovers at the ramp foot
    'drewno': '#5C3E27', 'metal': '#2B2B30', 'okno': '#F4B862', 'lina': '#7A6448',
}
EMIT = {'lod_blask': 2.2, 'okno': 2.0, 'klejnot': 0.8, 'klejnot2': 0.8}
ROUGH = {'lod': 0.22, 'lod2': 0.28, 'snieg': 0.75, 'sciezka': 0.85, 'zloto': 0.3, 'srebro': 0.25, 'klejnot': 0.15,
         'klejnot2': 0.15, 'metal': 0.45, 'jajo': 0.55}
METAL = {'zloto': 0.85, 'srebro': 0.85, 'metal': 0.5}
CTX = {'c_snow': '#DDE4EE', 'c_snow2': '#C9D3E0', 'c_rock': '#615A53', 'c_rock2': '#4F4A45', 'c_road': '#A39C94',
       'c_pine': '#22402D', 'c_pine2': '#294A35', 'c_trunk': '#3A2D22', 'c_far': '#3A4660', 'c_far2': '#465373',
       'c_farsnow': '#C8D2E4', 'c_man': '#3C4560', 'c_man2': '#7A4A2E', 'c_red': '#C22A22', 'c_harpy': '#2E2C3A', 'c_harpy2': '#4A4458'}
ALLPAL = dict(PAL, **CTX, ref='#FF00FF')

GROUP = 'rekwizyty'
BM = {}
LIGHTS = []   # (position, watts, colour)


SMOOTH = {'jajo'}


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def bm(m):
    g = 'ctx' if m.startswith('c_') else GROUP
    BM.setdefault(g, {})
    if m not in BM[g]:
        BM[g][m] = bmesh.new()
    return BM[g][m]


K = Kit(bm)


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    try:
        r = bmesh.ops.convex_hull(b, input=vs)
    except Exception:
        b.free()
        return
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def pole(m, a, b_, r, n=3, r2=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(an), r * math.sin(an), 0))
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


def tube(m, pts, radii, n=5, cap=True):
    """A tapering curved tube (bone, horn) through pts; ends in a point when the last radius is 0."""
    b = bm(m)
    rings = []
    pts = [Vector(p) for p in pts]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u).normalized()
        r = radii[i]
        if r <= 0.001:
            rings.append([b.verts.new(p)])
        else:
            rings.append([b.verts.new(p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * r)
                          for k in range(n)])
    for ra, rb in zip(rings, rings[1:]):
        if len(rb) == 1:
            for k in range(n):
                b.faces.new([ra[k], ra[(k + 1) % n], rb[0]])
        else:
            for k in range(n):
                b.faces.new([ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]])
    if cap and len(rings[0]) > 1:
        b.faces.new(list(reversed(rings[0])))
    if cap and len(rings[-1]) > 1:
        b.faces.new(rings[-1])


def prism(m, pts2, depth, M):
    """A flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


def rock(m, c, s, seed, n=12, flat=0.0, rz=None, rot=None):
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
    hull(m, pts, mtx(c, rot or (0, 0, rr.uniform(0, 6.28) if rz is None else rz)))


def drape(polys, lift, slope=0.6, pull=0.10, m='snieg'):
    """Snow on a rock's own facets: the polygons that face up (normal.z over `slope`) covered by a blanket that lies on
    the rock at its rim (drawn in by `pull`) and swells to `lift` between the rims"""
    up = []
    for q in polys:
        q = [Vector(p) for p in q]
        n = Vector((0, 0, 0))
        for i in range(len(q)):
            n += (q[i] - q[0]).cross(q[(i + 1) % len(q)] - q[0])
        if n.length > 0.05 and n.normalized().z > slope:
            up.append(q)
    if not up:
        return
    key = lambda p: (round(p.x, 3), round(p.y, 3), round(p.z, 3))
    edges = {}
    for q in up:
        for i in range(len(q)):
            e = frozenset((key(q[i]), key(q[(i + 1) % len(q)])))
            edges[e] = edges.get(e, 0) + 1
    rim = {k for e, n in edges.items() if n == 1 for k in e}
    cen = sum((p for q in up for p in q), Vector()) / sum(len(q) for q in up)
    for q in up:
        c = sum(q, Vector()) / len(q) + Vector((0, 0, lift))
        r = [p + (cen - p) * pull + Vector((0, 0, 0.03 + (0.0 if abs(cen.z - p.z) < 0.01 else 0.05))) if key(p) in rim
             else p + Vector((0, 0, lift * 0.8)) for p in q]
        for i in range(len(r)):
            K.face(m, [r[i], r[(i + 1) % len(r)], c])


def rockhull(m, pts, lift=0.0, slope=0.6, M=None):
    """a convex rock, with snow on its upper facets when `lift`"""
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if lift:
        drape([[v.co.copy() for v in f.verts] for f in b.faces], lift, slope)
    merge(b, m)


def boulder(m, c, s, seed, lift=0.35, n=12):
    rr = random.Random(seed)
    pts = []
    for k in range(n):
        z = -1 + 2 * (k + 0.5) / n
        a = k * 2.399 + rr.uniform(-0.3, 0.3)
        q = rr.uniform(0.8, 1.0)
        rad = math.sqrt(1 - z * z) * q
        pts.append((c[0] + rad * math.cos(a) * s[0], c[1] + rad * math.sin(a) * s[1], c[2] + z * q * s[2]))
    rockhull(m, pts, lift, 0.55)


def icicle(p, z, ln, r=0.3, rot=0.3):
    hull('lod', [(p[0] + r * math.cos(k * 2.1 + rot), p[1] + r * math.sin(k * 2.1 + rot), z) for k in range(3)]
         + [(p[0], p[1], z - ln)])


def crystal(c, h, seed, tilt=0.5, n=3, light=True):
    """A cluster of glowing ice crystals (5-sided spikes)."""
    rr = random.Random(seed)
    for k in range(n):
        hh = h * (1.0 if k == 0 else rr.uniform(0.45, 0.75))
        r = hh * rr.uniform(0.12, 0.17)
        M = mtx(c, (rr.uniform(-tilt, tilt), rr.uniform(-tilt, tilt), rr.uniform(0, 6.28)))
        pts = []
        for i in range(5):
            a = 2 * math.pi * i / 5
            pts += [(r * math.cos(a), r * math.sin(a), -0.6), (r * math.cos(a), r * math.sin(a), hh * 0.72)]
        pts.append((0, 0, hh))
        hull('lod_blask', pts, M)
    if light:
        LIGHTS.append((Vector(c) + Vector((0, 0, h * 0.5)), 50 * h, (0.45, 0.85, 1.0)))


def drift(c, rx, ry, h, seed, rz=None):
    rock('snieg', c, (rx, ry, h), seed, 14, flat=0.05, rz=rz)


# ---------------------------------------------------------------- small story props
def feather(c, yaw, L, m, pitch=0.0, roll=0.0):
    """A long feather: a vane bent along its quill (a fold of two leaves, seen from both sides), the quill's end at c,
    pointing along local +X."""
    w = L * 0.16
    M = mtx(c, (roll, pitch, yaw))
    a, b, t, d = (M @ Vector(p) for p in ((0, 0, 0), (L * 0.4, w, 0.07), (L, 0, 0.02), (L * 0.55, -w * 0.9, 0.07)))
    for q in ([a, d, t], [a, t, b], [a, t, d], [a, b, t]):
        K.face(m, q)


def bone(a, b_, r, m='kosc'):
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a)
    tube(m, [a + d * 0.06, a + d * 0.5, b_ - d * 0.06], [r * 0.85, r * 0.7, r * 0.85], 4)
    for p in (a, b_):
        rock(m, p, (r * 1.6, r * 1.6, r * 1.4), int(p.x * 13 + p.y * 7) & 0xffff, 7)


def skull(c, yaw, s=1.0, horns=True):
    """a mountain ram's skull (the harpies' prey)"""
    K.goat_skull(c, yaw, s)


def bone_pile(c, n, seed, spread=1.6):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = Vector((x + rr.uniform(-spread, spread), y + rr.uniform(-spread, spread), z + 0.2 + 0.15 * (k % 3)))
        an = rr.uniform(0, 6.28)
        bone(a, a + Vector((math.cos(an), math.sin(an), rr.uniform(-0.05, 0.05))) * rr.uniform(1.2, 2.4),
             rr.uniform(0.13, 0.2), 'kosc' if k % 3 else 'kosc2')
    if n >= 4:
        skull((x + rr.uniform(-0.5, 0.5), y + rr.uniform(-0.5, 0.5), z + 0.1), rr.uniform(0, 6.28), 0.8, rr.random() > 0.4)


def rag(top, yaw, w, h, m, seed, tilt=0.15):
    """A torn strip of cloth hanging from top (centre of its upper edge), jagged lower edge."""
    rr = random.Random(seed)
    n = 4
    pts = [(-w / 2, 0.0), (w / 2, 0.0)]
    for i in range(n, -1, -1):
        x = -w / 2 + w * i / n
        pts.append((x, -h * rr.uniform(0.55, 1.0) if i % 2 == 0 else -h * rr.uniform(0.3, 0.6)))
    pts = [pts[0], pts[1]] + pts[2:]
    M = mtx(top, (tilt, 0, yaw))
    # outline must be simple; order: top-left, top-right, then the jagged bottom right->left
    prism(m, [pts[0]] + [pts[1]] + pts[2:], 0.06, M)


def goblet(c, s=1.0, m='zloto', tip=0.0):
    x, y, z = c
    R = (tip, 0, 0)
    cyl(m, (x, y, z), 0.32 * s, 0.1 * s, 6, rot=R)
    cyl(m, (x, y, z), 0.09 * s, 0.6 * s, 4, rot=R)
    M = mtx((x, y, z), R)
    p = M @ Vector((0, 0, 0.55 * s))
    cyl(m, tuple(p), 0.2 * s, 0.5 * s, 6, 0.38 * s, rot=R)


def coins(c, r, seed, n=7):
    rr = random.Random(seed)
    x, y, z = c
    hull('zloto', [(x + r * math.cos(a) * rr.uniform(0.85, 1.05), y + r * math.sin(a) * rr.uniform(0.85, 1.05), z)
                   for a in [2 * math.pi * k / 8 for k in range(8)]] + [(x, y, z + r * 0.45),
                                                                         (x + 0.2 * r, y - 0.1 * r, z + r * 0.4)])
    for k in range(n):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(r * 0.8, r * 1.6)
        cyl('zloto', (x + d * math.cos(a), y + d * math.sin(a), z + 0.02), 0.28, 0.08, 6,
            rot=(rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), 0))


def gem(c, s, m='klejnot'):
    x, y, z = c
    hull(m, [(x + s, y, z), (x - s, y, z), (x, y + s, z), (x, y - s, z), (x, y, z + s * 1.3), (x, y, z - s * 0.9)])


def crown(c, s=1.0, rot=(0, 0, 0)):
    M = mtx(c, rot)
    cyl('zloto', c, 0.55 * s, 0.32 * s, 8, rot=rot)
    for k in range(6):
        a = 2 * math.pi * k / 6
        p = M @ Vector((0.5 * s * math.cos(a), 0.5 * s * math.sin(a), 0.28 * s))
        cyl('zloto', tuple(p), 0.12 * s, 0.4 * s, 3, 0.0, rot=rot)
    for k in (0, 2, 4):
        a = 2 * math.pi * k / 6 + 0.5
        p = M @ Vector((0.56 * s * math.cos(a), 0.56 * s * math.sin(a), 0.16 * s))
        gem(tuple(p), 0.1 * s, 'klejnot' if k else 'klejnot2')


def plate(c, r, rot):
    cyl('srebro', c, r, 0.07, 8, rot=rot)
    cyl('zloto', c, r * 0.3, 0.1, 6, rot=rot)


def loot_heap(p, kind, seed, a=0.0):
    """stolen shiny things lying together"""
    if kind == 0:
        coins(p, 0.9, seed, 6)
        goblet((p[0] + 0.5, p[1], p[2] + 0.35), 1.0, tip=0.35)
    elif kind == 1:
        coins(p, 0.8, seed, 4)
        crown((p[0], p[1], p[2] + 0.35), 1.1, (0.35, 0.15, a))
    elif kind == 2:
        plate((p[0], p[1], p[2] + 0.35), 1.0, (0.7, 0.2, a))
        gem((p[0] + 0.8, p[1] + 0.4, p[2] + 0.25), 0.26, 'klejnot2')
    elif kind == 3:
        goblet((p[0], p[1], p[2] + 0.2), 1.15, 'srebro', tip=1.2)
        coins((p[0] - 0.6, p[1] + 0.6, p[2]), 0.6, seed + 50, 4)
    else:
        coins(p, 0.85, seed, 5)
        gem((p[0], p[1], p[2] + 0.5), 0.32, 'klejnot')


# ---------------------------------------------------------------- the nest
def nest(name, c, r, seed, eggs=0, loot=1, bones=2, rags=2, under=1.0, banner=False, strands=4):
    """A harpy nest: withies woven in and out round a dished bed of straw, forked ends sticking out, long feathers stood
    in the wall, torn cloth woven in and hanging over it, bones; speckled eggs and stolen trinkets in the straw.
    c = floor centre."""
    global GROUP
    GROUP = name
    rr = random.Random(seed)
    x, y, z = c
    th = 0.24 * (r / 5) ** 0.5 + 0.08
    n = 10
    A = [2 * math.pi * k / n for k in range(n)]
    K.loft('galaz3', [[(x + r * 0.45 * math.cos(a), y + r * 0.45 * math.sin(a), z - 0.9 * under) for a in A],
                      [(x + r * 0.93 * math.cos(a), y + r * 0.93 * math.sin(a), z + 0.35) for a in A],
                      [(x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a), z + r * 0.2) for a in A]], bottom=under > 0.3)
    K.lining('slomka', 'slomka2', c, r, seed + 5, 0.5, int(r * 1.6))
    wall = r * 0.30
    big = r > 5.3
    K.weave(c, r, wall, seed, ('galaz3', 'galaz', 'galaz2', 'galaz'), strands, th * (1 if big else 1.2), 2.2 if big else 3.0)
    m = int(r * 1.3)
    for k in range(m):
        a = 2 * math.pi * (k + rr.uniform(0, 0.7)) / m
        base = Vector((x + r * 0.82 * math.cos(a), y + r * 0.82 * math.sin(a), z + rr.uniform(0.4, wall)))
        d = Vector((math.cos(a + rr.uniform(-0.8, 0.8)), math.sin(a + rr.uniform(-0.8, 0.8)), rr.uniform(-0.1, 0.7))).normalized()
        L = rr.uniform(1.8, 3.3) * (r / 5) ** 0.4
        K.tube(rr.choice(('galaz', 'galaz2', 'galaz3')), [base, base + d * L * 0.55, base + d * L + Vector((0, 0, rr.uniform(0.1, 0.5)))],
               [th * 0.8, th * 0.55, 0.03], 3)
        if k % 3 == 1:
            f0 = base + d * L * 0.5
            K.tube('galaz2', [f0, f0 + (d + Vector((-d.y, d.x, 0.7))).normalized() * L * 0.4], [th * 0.45, 0.02], 3)
    rim_z = z + wall + 0.3
    for k in range(bones):
        a = 2 * math.pi * k / max(1, bones) + rr.uniform(-0.4, 0.4) + 0.5
        t, o = Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))
        p = Vector((x, y, z)) + o * r * 0.98
        K.tube('kosc', [p + Vector((0, 0, 0.3)), p + o * 0.4 + t * 0.6 + Vector((0, 0, wall * 0.9)), p + t * 1.6 + Vector((0, 0, wall * 1.6))],
               [0.22, 0.2, 0.05], 4)
    # torn cloth hooked on the wall, hanging outside it
    for k in range(rags):
        a = 2 * math.pi * (k + rr.uniform(0.1, 0.7)) / max(1, rags) - 2.2
        p = (x + (r * 1.05 + 0.3) * math.cos(a), y + (r * 1.05 + 0.3) * math.sin(a), rim_z)
        rag(p, a + math.pi / 2, rr.uniform(0.9, 1.4), min(wall + 0.5, rr.uniform(1.6, 2.6)),
            ('szmata_r', 'szmata_n', 'szmata_b')[(k + seed) % 3], seed * 3 + k, tilt=-0.1)
    # feathers: long ones stood in the wall in twos and threes, down in the straw
    for k in range(max(4, int(r * 1.5))):
        a = 2 * math.pi * (k // 2 + 0.3 * (k % 2)) / max(2, int(r * 1.5) // 2) + rr.uniform(-0.1, 0.1)
        p = (x + r * 0.93 * math.cos(a), y + r * 0.93 * math.sin(a), rim_z - 0.7)
        feather(p, a + rr.uniform(-0.5, 0.5), rr.uniform(2.0, 3.2) * (1.15 if big else 1.0), ('pioro', 'pioro2', 'pioro', 'pioro3')[(k + seed) % 4],
                pitch=-rr.uniform(0.7, 1.25), roll=rr.uniform(-0.5, 0.5))
    for k in range(int(r * 0.7)):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.2, 0.6) * r
        feather((x + d * math.cos(a), y + d * math.sin(a), z + 0.66), rr.uniform(0, 6.28), rr.uniform(1.0, 1.8),
                rr.choice(('pioro', 'pioro2', 'pioro3')), pitch=-0.05)
    for k in range(eggs):
        a = 2 * math.pi * k / max(1, eggs) + 0.4
        d = 0.0 if eggs == 1 else r * 0.29
        K.egg((x + d * math.cos(a), y + d * math.sin(a), z + 0.42), rr.uniform(2.7, 3.2) * min(1.4, r / 5), seed * 11 + k,
              lie=rr.uniform(0.4, 1.2), yaw=a + rr.uniform(1.0, 2.2), mats=('jajo', 'jajo_c', 'jajo_w', 'lod_blask'),
              seg=10 if big else 8, spots=26 if big else 9)
    for k in range(loot):
        a = -math.pi / 2 + (k - (loot - 1) / 2) * 0.95 + 0.3 * (seed % 3)
        d = r * (0.62 if eggs else 0.4)
        loot_heap((x + d * math.cos(a), y + d * math.sin(a), z + 0.62), (seed + k) % 5, seed + k, a)
    if banner:
        # the stolen banner of the Lodowa Straznica stuck in the wall at a slant, its cloth caught on the pole itself
        a = 2.35
        b0 = Vector((x + r * 0.88 * math.cos(a), y + r * 0.88 * math.sin(a), z + 0.2))
        top = b0 + Vector((-1.5, 0.4, 8.2))
        pole('drewno', b0, top, 0.18, 5)
        hull('zloto', [top + Vector((dx, dy, dz)) for dx, dy, dz in ((0.25, 0, 0), (-0.25, 0, 0), (0, 0.25, 0), (0, -0.25, 0), (-0.1, 0, 0.8))])
        d = (b0 - top).normalized()
        e = Vector((1, -0.15, -0.12))
        P = lambda u, v, o=0.0: top + d * (0.4 + v) + e * u + Vector((0, -0.07 + 0.35 * math.sin(u * 1.3) - o, 0))
        for u0, u1 in ((0.0, 1.0), (1.0, 2.0), (2.0, 3.1)):
            lo0, lo1 = 4.4 - 0.5 * u0 + (0.6 if u0 == 1 else 0), 4.4 - 0.5 * u1 + (0.6 if u1 == 1 else 0) - (1.3 if u1 > 3 else 0)
            q = [P(u0, 0.0), P(u0, lo0), P(u1, lo1), P(u1, 0.0)]
            K.face('sztandar', q)
            K.face('sztandar', [p + Vector((0, 0.05, 0)) for p in reversed(q)])
            K.face('herb', [P(u0, 0.35, 0.04), P(u0, 0.75, 0.04), P(u1, 0.75, 0.04), P(u1, 0.35, 0.04)])


# ---------------------------------------------------------------- spires, ledges, the arch
def ring(cx, cy, z, r, k, rr, asp, rot, jit=(0.78, 1.08), tilt=(0.0, 0.0)):
    out = []
    for j in range(k):
        a = 2 * math.pi * j / k + rr.uniform(-0.22, 0.22)
        q = rr.uniform(*jit)
        u, v = r * q * math.cos(a), r * q * math.sin(a) * asp
        px = u * math.cos(rot) - v * math.sin(rot)
        py = u * math.sin(rot) + v * math.cos(rot)
        out.append(Vector((cx + px, cy + py, z + px * tilt[0] + py * tilt[1])))
    return out


def column(x, y, z0, h, r0, rtop, rr, mats, asp, rot, lean, pointed, steps=0.5, k=7, topcap=True):
    """One faceted rock column: rings that shrink and wander, joined into hulls; now and then a step (the next ring
    starts narrower) with snow on it. Returns the top centre and top ring."""
    n = max(3, round(h / 6.5))
    hs = [rr.uniform(0.75, 1.25) for _ in range(n)]
    sc_ = h / sum(hs)
    hs = [v * sc_ for v in hs]
    f = (rtop / r0) ** (1 / n)
    cx, cy, z = x, y, z0
    lo = ring(cx, cy, z - 1.2, r0 * 1.08, k, rr, asp, rot)
    for i in range(n):
        th = hs[i]
        r1 = r0 * f ** (i + 1) * rr.uniform(0.9, 1.1)
        nx = cx + lean[0] * th / h + rr.uniform(-0.12, 0.12) * r1
        ny = cy + lean[1] * th / h + rr.uniform(-0.12, 0.12) * r1
        last = i == n - 1
        tilt = (rr.uniform(-0.18, 0.18), rr.uniform(-0.18, 0.18)) if not last else (0.0, 0.0)
        hi = ring(nx, ny, z + th, r1, k, rr, asp, rot + rr.uniform(-0.3, 0.3), tilt=tilt)
        pts = lo + hi
        if last and pointed:
            apex = Vector((nx + rr.uniform(-0.4, 0.4) * r1, ny + rr.uniform(-0.4, 0.4) * r1, z + th + r1 * 1.6))
            pts = lo + [apex] + [Vector((nx, ny, z + th)) + (p - Vector((nx, ny, z + th))) * 0.55 for p in hi]
        # a bulge half way: facets that are not straight
        mid = ring((cx + nx) / 2, (cy + ny) / 2, z + th * rr.uniform(0.35, 0.65), (r1 + r0 * f ** i) / 2 * 1.06, 3, rr,
                   asp, rot + 0.5)
        cen = Vector((nx, ny, z + th))
        step = not last and rr.random() < steps
        rockhull(mats[i % len(mats)], pts + mid, (1.1 if step else 0.45) if step or last else 0.0, 0.5)
        if step or last and not pointed:
            for p in hi:
                if rr.random() < 0.42:
                    q = cen + (p - cen) * 0.97
                    icicle((q.x, q.y), q.z - 0.12, rr.uniform(0.7, 2.2), rr.uniform(0.18, 0.3))
        if not last:
            if step:
                lo = [cen + (p - cen) * rr.uniform(0.72, 0.84) for p in hi]
                lo = [Vector((p.x, p.y, p.z - 0.4)) for p in lo]
            else:
                lo = hi
        cx, cy, z = nx, ny, z + th
    return Vector((cx, cy, z)), hi


def stack(x, y, z0, h, r0, rtop, rr, asp, rot, lean):
    """A pillar of upright splinters: four broken ones carry the flat top, lower ones lean on them all round, each
    ending in a slanted break with snow on it; the gaps between them are the pillar's cracks. Returns the top's centre."""
    tones = ('skala', 'skala2', 'skala3', 'skala')
    E = lambda d, a: Vector((d * math.cos(a) * math.cos(rot) - d * asp * math.sin(a) * math.sin(rot),
                             d * math.cos(a) * math.sin(rot) + d * asp * math.sin(a) * math.cos(rot), 0))

    def splinter(a, d0, d1, q0, q1, z1, parts, m, flat, lift):
        """from the ground at distance d0 (radius q0) to z1 at d1 (radius q1), broken across into `parts`"""
        k = 6 if flat else 5
        turn = rr.uniform(0, 1.2)
        jit = [rr.uniform(0.78, 1.12) for _ in range(k)]
        H = z1 - z0
        lo = -1.0
        for p in range(parts):
            hi = H * (p + 1) / parts * (rr.uniform(0.86, 1.08) if p < parts - 1 else 1)
            last = p == parts - 1
            sx, sy = rr.uniform(-0.35, 0.35), rr.uniform(-0.35, 0.35)
            pts = []
            for z, sw in ((lo, 1.0), ((lo + hi) / 2, 1.06), (hi, 0.97)):
                t = max(0.0, z) / H
                c = Vector((x, y, z0 + z)) + E(d0 + (d1 - d0) * t, a) + Vector((lean[0], lean[1], 0)) * (t * H / h)
                q = (q0 + (q1 - q0) * t) * sw
                top_ = z == hi
                for i in range(k):
                    b = a + turn + 2 * math.pi * i / k + rr.uniform(-0.12, 0.12)
                    e = Vector((math.cos(b), math.sin(b), 0)) * q * jit[i]
                    dz = 0.0
                    if top_ and last and not flat:      # the break slants down outward
                        dz = -e.dot(E(1, a).normalized()) * 0.55 + rr.uniform(-0.3, 0.3)
                    pts.append(c + e + Vector((sx, sy, dz)))
            rockhull(m, pts, lift if last or rr.random() < 0.5 else 0.0, 0.45)
            if last or rr.random() < 0.5:
                for i in range(k):
                    if rr.random() < 0.3:
                        v = pts[2 * k + i]
                        icicle((v.x, v.y), v.z - 0.15, rr.uniform(0.7, 2.0), rr.uniform(0.16, 0.26))
            lo = hi - 0.3
    big = max(3, round(h / 13))
    for k in range(4):
        a = 2 * math.pi * k / 4 + rr.uniform(-0.2, 0.2)
        splinter(a, r0 * 0.34, rtop * 0.45, r0 * 0.5, rtop * 0.62, z0 + h - (0.0, 0.25, 0.1, 0.4)[k], big - k % 2, tones[k], True, 0.35)
    n = 8
    for k in range(n):
        a = 2 * math.pi * (k + rr.uniform(-0.25, 0.25)) / n + 0.4
        f = (0.86, 0.34, 0.58, 0.2, 0.7, 0.42, 0.26, 0.5)[(k * 3 + int(x)) % 8] * rr.uniform(0.92, 1.08)
        d1 = r0 * 0.74 + (rtop * 0.95 - r0 * 0.74) * f ** 1.5
        splinter(a, r0 * 0.78, d1, r0 * rr.uniform(0.30, 0.40), r0 * rr.uniform(0.22, 0.30), z0 + h * f, 2 if f > 0.6 else 1,
                 tones[(k + 1) % 4], False, 0.55)
    return Vector((x + lean[0], y + lean[1], z0 + h))


def fin(x, y, z0, h, r0, rr, rot, lean):
    """A sharp crag without a nest: three upright slabs of split rock side by side, each broken across and set off a
    little, its head struck off at a steep slant; low splinters round the foot. Returns the top."""
    U, N = Vector((math.cos(rot), math.sin(rot), 0)), Vector((-math.sin(rot), math.cos(rot), 0))
    tones = ('skala', 'skala3', 'skala2')
    C = Vector((x, y, 0))

    def slab(cen, half, thick, H, parts, m, slope, twist, shrink):
        u, n = Matrix.Rotation(twist, 3, 'Z') @ U, Matrix.Rotation(twist, 3, 'Z') @ N
        shape = [(-1.0, -0.35), (-0.55, -1.0), (0.6, -0.9), (1.0, -0.2), (0.7, 0.95), (-0.65, 0.85)]
        shape = [(a * rr.uniform(0.88, 1.1), b * rr.uniform(0.88, 1.1)) for a, b in shape]
        lo = -1.0
        for p in range(parts):
            last = p == parts - 1
            hi = H * (p + 1) / parts * (1.0 if last else rr.uniform(0.9, 1.12))
            off = u * rr.uniform(-0.45, 0.45) + n * rr.uniform(-0.3, 0.3) if p else Vector()
            pts, head = [], []
            for z in (lo, hi):
                t = max(0.0, z) / H
                k = 1 - shrink * t
                for a, b in shape:
                    q = C + cen * (1 - 0.35 * t) + Vector((lean[0], lean[1], 0)) * (t * H / h) + off + u * (a * half * k) + n * (b * thick * k)
                    zz = z
                    if z == hi and last:         # the struck-off head: high on one side, a chip gone from its corner
                        zz = H - (1 + a * math.copysign(1, slope)) * half * k * abs(slope) - max(0.0, b) * thick * 0.5
                    elif z == hi:
                        zz = z + a * half * 0.08 * math.copysign(1, slope)
                    pts.append(Vector((q.x, q.y, z0 + zz)))
            if last:
                i = max(range(6, 12), key=lambda i: pts[i].z)
                j = 6 + (i - 6 + (1 if pts[6 + (i - 5) % 6].z > pts[6 + (i - 7) % 6].z else -1)) % 6
                top_ = pts[i].copy()
                pts[i] = top_.lerp(pts[j], 0.3) + Vector((0, 0, -0.1 * half))
                pts.append(top_.lerp(sum(pts[6:12], Vector()) / 6, 0.16) + Vector((0, 0, -0.35)))
            rockhull(m, pts, 0.5 if last or rr.random() < 0.5 else 0.0, 0.42)
            lo = hi - 0.5
    g = r0 * 0.4
    side = rr.choice((-1, 1))
    slab(Vector(), r0 * 0.60, g * 0.62, h, 3, tones[0], 0.95 * side, 0.0, 0.42)
    slab(N * g * 1.15 + U * r0 * 0.12 * side, r0 * 0.56, g * 0.58, h * rr.uniform(0.66, 0.74), 2, tones[1], 0.8 * side, rr.uniform(-0.15, 0.15), 0.34)
    slab(-N * g * 1.2 - U * r0 * 0.15 * side, r0 * 0.52, g * 0.6, h * rr.uniform(0.44, 0.54), 2, tones[2], -0.75 * side, rr.uniform(-0.15, 0.15), 0.28)
    for k in range(3):
        a = rot + 2 * math.pi * (k + rr.uniform(0.1, 0.5)) / 3
        o = Vector((math.cos(a), math.sin(a), 0)) * r0 * 0.72
        slab(o, r0 * rr.uniform(0.26, 0.34), r0 * rr.uniform(0.2, 0.26), h * rr.uniform(0.16, 0.3), 1, tones[k], rr.choice((-0.7, 0.7)), rr.uniform(-0.9, 0.9), 0.2)
    return C + Vector((lean[0], lean[1], z0 + h))


def spire(name, x, y, h, r0, seed, rtop=None, lean=(0.0, 0.0), pointed=False, z0=0.0, caps=0.85, blades=2):
    """A tall rock spire: a main faceted column with 2-4 lower side blades grown onto it (a crag, not a pillar),
    snow on the steps and blade tops, icicles under the lips. Returns the top centre (x, y, z) for a nest."""
    global GROUP
    GROUP = name
    rr = random.Random(seed * 31 + 7)
    rtop = rtop or max(2.6, r0 * 0.38)
    asp = rr.uniform(0.68, 0.85)
    rot = rr.uniform(0, 3.14)
    mats = [('skala', 'skala2', 'skala3')[(seed + j) % 3] for j in range(3)]
    if pointed:
        top = fin(x, y, z0, h, r0, rr, rot, lean)
        blades = 0
    else:
        top = stack(x, y, z0, h, r0, rtop, rr, asp, rot, lean)
        blades = 0
    for b in range(blades):
        a = rot + 2 * math.pi * (b + rr.uniform(0.1, 0.6)) / blades
        d = r0 * rr.uniform(0.55, 0.8)
        bh = h * rr.uniform(0.3, 0.68)
        br = r0 * rr.uniform(0.45, 0.62)
        bx, by = x + d * math.cos(a), y + d * math.sin(a)
        blean = (math.cos(a) * bh * 0.08 + lean[0] * bh / h, math.sin(a) * bh * 0.08 + lean[1] * bh / h)
        column(bx, by, z0, bh, br, br * rr.uniform(0.35, 0.55), rr, mats[::-1], asp * rr.uniform(0.8, 1.2),
               rot + rr.uniform(-0.6, 0.6), blean, rr.random() < 0.6, steps=0.6, k=6)
    # snow drift around the foot
    if z0 < 0.5:
        for k in range(3):
            a = rr.uniform(0, 6.28)
            drift((x + r0 * 0.95 * math.cos(a), y + r0 * 0.95 * math.sin(a), 0.0), r0 * 0.6, r0 * 0.38, 1.4,
                  seed * 5 + k, a)
    return (top.x, top.y, top.z + (0.35 if not pointed else 0.0))


def ledge(name, c, yaw, L, D, seed, ice=True):
    """A narrow rock shelf sticking out of a cliff (local +Y = out), snow on top, icicles under the lip.
    Returns the shelf's top centre."""
    global GROUP
    GROUP = name
    rr = random.Random(seed)
    x, y, z = c
    R = Euler((0, 0, yaw)).to_matrix()
    P = lambda u, v, w: tuple(Vector((x, y, z)) + R @ Vector((u, v, w)))
    pts = [P(u, v, w) for u in (-L / 2, L / 2) for v in (-2.0, D) for w in (0.0, -1.0)]
    pts += [P(rr.uniform(-L / 3, L / 3), D * 0.3 - 2.0, -2.6), P(0, -2.5, -3.5)]
    pts[2] = P(-L / 2 + 0.4, D, -0.1)
    rockhull('skala2', pts, 0.4)
    if ice:
        for k in range(int(L / 1.1)):
            u = -L / 2 + 0.5 + k * 1.1 + rr.uniform(-0.2, 0.2)
            icicle(P(u, D - 0.25, 0)[:2], z - 0.6, rr.uniform(0.8, 2.4), 0.24)
    return P(0, D * 0.45, 0.45)


def arch(name, a, b_, apex, r, seed):
    """A natural rock arch between two spires: chunky rock blobs along a bowed curve, snow on top, icicles under."""
    global GROUP
    GROUP = name
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    N = 8
    cen = []
    for i in range(N + 1):
        t = i / N
        p = a.lerp(b_, t)
        p.z += 4 * (apex - (a.z + b_.z) / 2) * t * (1 - t)
        cen.append(p)
    blobs, RS = [], []
    for i, p in enumerate(cen):
        rr_ = r * (1.35 - 0.5 * math.sin(math.pi * i / N)) * rr.uniform(0.85, 1.2)
        RS.append(rr_)
        blob = []
        for k in range(9):
            u = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))).normalized()
            blob.append(p + Vector((u.x * rr_, u.y * rr_, u.z * rr_ * 0.8)))
        blobs.append(blob)
    for i in range(N):
        rockhull(('skala', 'skala2', 'skala3')[i % 3], blobs[i] + blobs[i + 1], 0.4, 0.72)
    d = (b_ - a)
    side = Vector((-d.y, d.x, 0)).normalized()
    for i in range(1, N - 1):
        p0, p1 = cen[i], cen[i + 1]
        rr_ = min(RS[i], RS[i + 1]) * 0.9
        for s in (-1, 0.0, 1):
            q = (p0 + p1) / 2 + side * s * rr_ * 0.4
            icicle((q.x, q.y), q.z - rr_ * 0.65, rr.uniform(1.0, 2.8), 0.3)
        if i % 2 == 0:     # a rough chunk hanging under the span
            q = (p0 + p1) / 2 - Vector((0, 0, rr_ * 0.7))
            rock('skala_c', tuple(q), (rr_ * 0.7, rr_ * 0.5, rr_ * 0.6), seed * 9 + i, 8)
    return cen[N // 2] + Vector((0, 0, r * 0.75))


# ---------------------------------------------------------------- the plateau and the ramp
PCX, PCY = 0.0, 14.0
PA, PB = 23.0, 18.0          # top half-axes (superellipse p=4); bottom 28 x 23
PTOP = 14.0
RAMP = [(-38.0, -18.0, 0.0), (-16.0, -15.0, 3.2), (6.0, -13.0, 6.4), (22.0, -10.0, 9.2), (29.5, -1.0, 11.6),
        (29.5, 9.0, 13.8), (21.0, 14.0, 14.6)]
RAMP_W = 6.4


def sup(a, b, t, p=4.0):
    c, s = math.cos(t), math.sin(t)
    return (a * math.copysign(abs(c) ** (2 / p), c), b * math.copysign(abs(s) ** (2 / p), s))


def near_ramp(x, y, d):
    return under_path(x, y)[0] < d


def under_path(x, y):
    """the ramp's path nearest a point: distance, its height there, the side (+1: towards the plateau)"""
    best = None
    for (x0, y0, z0), (x1, y1, z1) in zip(RAMP, RAMP[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / (vx * vx + vy * vy)))
        dx, dy = x - x0 - vx * t, y - y0 - vy * t
        d = math.hypot(dx, dy)
        if best is None or d < best[0]:
            best = (d, z0 + (z1 - z0) * t, math.copysign(1, vx * dy - vy * dx))
    return best


# the beds of the rock: thick hard ones that stand out, thin soft ones eaten back between them; the same heights run
# through the plateau, the ramp's wall and the fall's cliff
BEDS = [-0.8, 2.6, 3.8, 7.2, 8.3, 11.4, 14.0]
OUT = [5.0, 3.5, 3.2, 1.7, 1.5, 0.0]            # how far each stands out from the plateau's top outline
TONES = (('skala', 'skala', 'skala3'), ('skala2', 'skala_c', 'skala2'))


def lie(z, p):
    """the beds do not lie level: a slow swell, none at the ground nor at the top"""
    k = max(0.0, min(1.0, z / 2.5)) * max(0.0, min(1.0, (PTOP - z) / 2.5)) if z < PTOP + 0.1 else 1.0
    return z + k * (0.75 * math.sin(0.12 * p.x + 0.10 * p.y + 1.0) + 0.4 * math.sin(0.27 * p.x - 0.21 * p.y))


def bed(line, z0, z1, rr, k, depth=2.2, snow=0.0, top=None, skip=None, wide=None, core=True, closed=False, cap=None, back=False):
    """One bed of a rock wall along `line` (points, the open air on its right hand): separate blocks with dark joints
    between them, each face broken into facets, its upper edge worn, its corners not square; `snow`: how far the bed
    over it stands back (snow lies drifted on that ledge). `top`: (x, y) -> the height that cuts the bed off (a climbing
    path); `skip`: (x, y, z1) -> True where nobody sees the wall; `back`: the blocks closed behind (a wall standing free)."""
    pts = [Vector((p[0], p[1], 0)) for p in line]
    if closed:
        pts.append(pts[0])
    ls = [0.0]
    for p, q in zip(pts, pts[1:]):
        ls.append(ls[-1] + (q - p).length)

    def at(l):
        l = min(max(l, 0.0), ls[-1])
        i = next(i for i in range(len(ls) - 1) if l <= ls[i + 1] + 1e-6)
        d = (pts[i + 1] - pts[i]).normalized()
        return pts[i] + d * (l - ls[i]), Vector((d.y, -d.x, 0))
    thick = z1 - z0 > 1.8
    lo, hi = wide or ((4.0, 8.0) if thick else (2.6, 5.5))
    l = 0.0
    while l < ls[-1] - 0.4:
        w = rr.uniform(lo, hi)
        if ls[-1] - l - w < lo * 0.6:
            w = ls[-1] - l
        g = rr.uniform(0.10, 0.22)
        (a, na), (b, nb), (mid, nm) = at(l + g), at(l + w - g), at(l + w / 2)
        l += w
        if skip and skip(mid.x, mid.y, z1):
            continue
        za, zb = lie(z0, a), lie(z0, b)
        ha, hb = lie(z1, a), lie(z1, b)
        through = thick and cap is None and rr.random() < 0.28     # a block through the soft bed over it
        if through:
            ha, hb = ha + 0.95, hb + 0.95
        ta, tb = (min(ha, top(a.x, a.y)), min(hb, top(b.x, b.y))) if top else (ha, hb)
        if max(ta - za, tb - zb) < 0.45:
            continue
        cutoff = top and min(ta - ha, tb - hb) < -0.01
        if not cutoff and thick and not through and cap is None:
            q = rr.choice((0.0, 0.1, 0.25, 0.9)) * (0 if back else 1)       # broken lower (a free wall: no holes through it)
            ta, tb = ta - q * rr.uniform(0.6, 1.2), tb - q * rr.uniform(0.6, 1.2)
        ta, tb = max(ta, za + 0.1), max(tb, zb + 0.1)
        if cap is not None:
            ta = tb = cap(mid.x, mid.y) if rr.random() < 0.85 else cap(mid.x, mid.y) - 0.5
        o = rr.uniform(-0.6, 0.8) if thick else rr.uniform(-0.3, 0.3)
        if through:
            o = max(o, 0.35)
        along = Vector((-nm.y, nm.x, 0))
        j = lambda q=0.3: rr.uniform(-q, q)
        # the front: two foot corners, two shoulders, the worn edge over them, one knuckle in the middle
        sk = 0.45 if thick else 0.3
        f0, f1 = a + na * (o + 0.2 + j(0.4)) + along * j(sk), b + nb * (o + 0.2 + j(0.4)) + along * j(sk)
        s0, s1 = a + na * (o + j(0.35)) + along * j(sk), b + nb * (o + j(0.35)) + along * j(sk)
        e = rr.uniform(0.3, 0.75) if thick else 0.18
        e0, e1 = s0 - na * e, s1 - nb * e
        r0, r1 = a - na * depth, b - nb * depth
        V = lambda p, z: Vector((p.x, p.y, z))
        zf0, zf1 = max(za + 0.05, ta - e * rr.uniform(0.8, 1.5)), max(zb + 0.05, tb - e * rr.uniform(0.8, 1.5))
        F0, F1, S0, S1, E0, E1 = V(f0, za), V(f1, zb), V(s0, zf0), V(s1, zf1), V(e0, ta), V(e1, tb)
        R0, R1 = V(r0, ta), V(r1, tb)
        m = rr.choice(TONES[0 if thick else 1])
        if thick:
            kn = V(a.lerp(b, rr.uniform(0.3, 0.7)) + nm * (o + rr.uniform(0.35, 0.95)), min(za, zb) + (min(ta, tb) - min(za, zb)) * rr.uniform(0.35, 0.7))
            for q in ((F0, F1), (F1, S1), (S1, S0), (S0, F0)):
                K.face(m, [q[0], q[1], kn])
        else:
            K.face(m, [F0, F1, S1, S0])
        K.face(m, [S0, S1, E1, E0])
        K.face(m, [E0, E1, R1, R0])
        K.face(m, [V(r0, za), F0, S0, E0, R0])
        K.face(m, [F1, V(r1, zb), R1, E1, S1])
        if z0 > 0:
            K.face(m, [F1, F0, V(r0, za), V(r1, zb)])
        if back:
            K.face(m, [V(r1, zb), V(r0, za), R0, R1])
        if snow and not cutoff and rr.random() < 0.88:
            # a drift against the bed above, thinning out to the ledge's edge
            i0, i1 = rr.uniform(0.0, 0.12), rr.uniform(0.0, 0.12)
            n = 3
            fr, bk = [], []
            for q in range(n + 1):
                t = i0 + (1 - i0 - i1) * q / n
                p, r = E0.lerp(E1, t), R0.lerp(R1, t)
                d = (r - p).normalized()
                fr.append(p + d * rr.uniform(0.05, 0.4) + Vector((0, 0, 0.03)))
                bk.append(p + d * (snow + 0.9) + Vector((0, 0, 0.05 if q in (0, n) else snow * rr.uniform(0.35, 0.6) + 0.15)))
            for q in range(n):
                K.face('snieg', [fr[q], fr[q + 1], bk[q + 1], bk[q]])
    if core:
        # the dark of the joints
        n = max(2, int(ls[-1] / 5)) if not closed else 26
        for i in range(n):
            (a, na), (b, nb) = at(ls[-1] * i / n), at(ls[-1] * (i + 1) / n)
            if skip and skip((a.x + b.x) / 2, (a.y + b.y) / 2, z1):
                continue
            a, b = a - na * (2.5 if back else 0.8), b - nb * (2.5 if back else 0.8)
            ta, tb = (min(z1, top(a.x, a.y)), min(z1, top(b.x, b.y))) if top else (z1, z1)
            if min(ta, tb) - 0.35 > z0 + 0.2:
                q = [Vector((a.x, a.y, z0 - 0.8)), Vector((b.x, b.y, z0 - 0.8)), Vector((b.x, b.y, tb - 0.35)), Vector((a.x, a.y, ta - 0.35))]
                K.face('rysa', q)
                if back:
                    K.face('rysa', [p - na * 0.1 for p in reversed(q)])


def outline(e, n=60):
    """the plateau's outline `e` studs out from its top: no smooth oval, bays and noses"""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        px, py = sup(PA + e, PB + e, t)
        w = (0.7 * math.sin(3 * t + 0.7) + 0.55 * math.sin(7 * t + 2.0)) * min(1.0, 0.35 + e / 4)
        q = 1 + w / math.hypot(px, py)
        out.append((PCX + px * q, PCY + py * q))
    return out


def plateau():
    """The plateau: beds of cracked blocks one over the other, stepping back in ledges with drifted snow; the snow of
    its top thinning out over the rim's stones."""
    global GROUP
    GROUP = 'plaskowyz'
    rr = random.Random(41)

    def hidden(x, y, z1):
        d, z, side = under_path(x, y)
        return d < RAMP_W / 2 + 6.0 and side > 0 and z - 0.6 > z1
    for k, (z0, z1) in enumerate(zip(BEDS, BEDS[1:])):
        last = k == len(BEDS) - 2
        rim = lambda x, y: PTOP - 0.05 if near_ramp(x, y, 8.5) and under_path(x, y)[1] > 12 else PTOP + 0.5 * math.sin(x * 0.55) * math.cos(y * 0.6) + 0.1
        bed(outline(OUT[k]), z0, z1, rr, k, snow=0.0 if last else OUT[k] - OUT[k + 1], skip=hidden, closed=True, cap=rim if last else None)
    # the snow on top: level in the middle, going down between and under the rim's stones
    N = 40
    A = [2 * math.pi * i / N for i in range(N)]

    def ring(e, z, jit=0.0, dz=0.0):
        out = []
        for t in A:
            px, py = sup(PA + e + rr.uniform(-jit, jit), PB + e + rr.uniform(-jit, jit), t)
            out.append((PCX + px, PCY + py, z + rr.uniform(-dz, dz)))
        return out
    K.loft('snieg', [ring(-0.7, PTOP - 0.3, 0.8, 0.25), ring(-2.5, PTOP + 0.35, 0.7, 0.1), ring(-4.8, PTOP + 0.55)], top='snieg')
    # outcrops along the back edge (the front and middle stay open for the fight), drifts leaning on them
    for k, (x, y, s) in enumerate(((-19, 25, 2.5), (-20.5, 15, 1.7), (20.0, 27.5, 2.0), (-13, 30.2, 1.6), (10, 30.6, 1.7), (20.5, 21.0, 1.3))):
        boulder(('skala', 'skala3')[k % 2], (x, y, PTOP + 0.5), (s * 1.4, s, s * 1.15), 600 + k)
    for k, (x, y) in enumerate(((-15.5, 28.5), (2, 31), (-20, -0.5))):
        drift((x, y, PTOP + 0.45), 3.0, 1.9, 0.8, 700 + k)
    crystal((-21.0, 9.5, PTOP + 0.4), 3.2, 71)
    crystal((18.5, 25.5, PTOP + 0.4), 2.6, 72)


def offset(v):
    """the ramp's path moved `v` to its left (towards the plateau; right: minus), mitred at the bends"""
    out = []
    for i, (x, y, z) in enumerate(RAMP):
        ds = [Vector((q[0] - p[0], q[1] - p[1])).normalized() for p, q in zip(RAMP, RAMP[1:])]
        d0, d1 = ds[max(0, i - 1)], ds[min(len(ds) - 1, i)]
        n0, n1 = Vector((-d0.y, d0.x)), Vector((-d1.y, d1.x))
        m = (n0 + n1).normalized()
        m = m / max(0.6, m.dot(n1))
        out.append(Vector((x + m.x * v, y + m.y * v, z)))
    return out


def ramp():
    """The way up the plateau's flank: one closed flight of worn rock steps (0.4 high, one mesh round all the bends), snow
    trodden grey in the middle and banked at the sides, on a wall of the same beds as the plateau's; edge stones of the wall
    standing over the way here and there; the harpies' marks."""
    global GROUP
    GROUP = 'rampa'
    rr = random.Random(55)
    W = RAMP_W / 2
    # lateral lines: over the wall's edge, the outer bank, the trodden middle, the inner bank, into the plateau
    V = (-W - 0.45, -W + 0.35, -W + 1.5, W - 1.3, W - 0.1, W + 7.0)
    DZ = (-0.12, 0.30, 0.0, 0.0, 0.34, 0.75)
    lines = [offset(v) for v in V]
    lens = [math.dist(a[:2], b[:2]) for a, b in zip(RAMP, RAMP[1:])]
    total = sum(lens)

    def at(l, k, jit=0.0):
        """the point on lateral line k at length l along the path"""
        l = min(max(l + jit, 0.0), total)
        i = 0
        while i < len(lens) - 1 and l > lens[i]:
            l -= lens[i]
            i += 1
        p = lines[k][i].lerp(lines[k][i + 1], min(1.0, l / lens[i]))
        return p

    def height(l):
        i = 0
        while i < len(lens) - 1 and l > lens[i]:
            l -= lens[i]
            i += 1
        return RAMP[i][2] + (RAMP[i + 1][2] - RAMP[i][2]) * min(1.0, l / lens[i])
    # the treads: each level across, meeting the next at a riser of bare rock
    cuts = [2.0]
    while cuts[-1] < total - 3.2:
        cuts.append(cuts[-1] + 0.4 / max(0.05, (height(cuts[-1] + 2) - height(cuts[-1])) / 2) * rr.uniform(0.85, 1.15))
    cuts.append(total)
    edge = [[0.0 if i in (0, len(cuts) - 1) else rr.uniform(-0.45, 0.45) for _ in V] for i in range(len(cuts))]
    # by the foot nothing leans on the plateau yet: the inner side stops at its own bank
    reach = lambda l: min(1.0, max(0.0, (l - 7.0) / 9.0))
    prev = None
    for i, (l0, l1) in enumerate(zip(cuts, cuts[1:])):
        z = min(height((l0 + l1) / 2) + 0.06, PTOP + 0.42)
        lo, hi = [], []
        for k in range(len(V)):
            a, b = at(l0, k, edge[i][k]), at(l1, k, edge[i + 1][k])
            fade = min(1.0, max(0.0, (total - 1.5 - (l0 + l1) / 2) / 4.0))    # nothing banked where it runs in under the top's snow
            if k == len(V) - 1:
                a0, b0 = at(l0, k - 1, edge[i][k]), at(l1, k - 1, edge[i + 1][k])
                a, b = a0.lerp(a, 0.2 + 0.8 * reach(l0)), b0.lerp(b, 0.2 + 0.8 * reach(l1))
                q = DZ[k] * fade * reach(l0) - 0.12 * (1 - reach(l0))
            else:
                q = DZ[k] * fade
            j = rr.uniform(-0.05, 0.05)
            lo.append(Vector((a.x, a.y, z + q + j)))
            hi.append(Vector((b.x, b.y, z + q + j)))
            if k == len(V) - 1:     # (it runs in under the plateau's own snow)
                lo[k].z, hi[k].z = min(lo[k].z, PTOP + 0.2), min(hi[k].z, PTOP + 0.2)
        for k in range(len(V) - 1):
            m = 'sciezka' if k == 2 else 'snieg'
            K.face(m, [lo[k], hi[k], hi[k + 1], lo[k + 1]])
            foot = prev or [Vector((p.x, p.y, -0.3)) for p in lo]
            K.face('skala3' if k == 2 else 'skala', [foot[k], lo[k], lo[k + 1], foot[k + 1]])
        prev = hi
    # the wall under it: the outer side all along, the inner side by the foot
    level = lambda x, y: under_path(x, y)[1] - 0.05
    wall = offset(-W - 0.55)
    run = lambda pts, z: [(p.x, p.y) for p in pts]
    rnd = random.Random(56)
    for k, (z0, z1) in enumerate(zip(BEDS, BEDS[1:])):
        o = (0.5, -0.1)[k % 2] + (5 - k) * 0.07
        bed(run(offset(-W - 0.15 - o), 0), z0, z1 if k < 5 else 15.0, rnd, k, depth=1.2 + o, top=level,
            snow=0.0, wide=(3.0, 6.5) if k % 2 == 0 else (2.4, 4.6))
    inner = [(p.x, p.y) for p in offset(W + 0.9)][:2]
    inner = [(inner[0][0] + (inner[1][0] - inner[0][0]) * t, inner[0][1] + (inner[1][1] - inner[0][1]) * t) for t in (0.65, 0.0)]
    bed(inner, -0.8, 2.6, rnd, 0, depth=1.4, top=level)
    # stones of the wall's edge standing over the way, fallen blocks at its foot (in groups, never in a row)
    for k, (l, s) in enumerate(((9, 0.8), (17.5, 1.0), (19.5, 0.7), (31, 1.1), (47, 0.9), (49, 1.2), (60, 1.0), (71, 1.1), (73, 0.8), (84, 1.0))):
        p = at(l, 0)
        boulder(('skala', 'skala3', 'skala2')[k % 3], (p.x, p.y, height(l) + 0.1), (s * 1.2, s * 0.85, s), 950 + k, 0.25, 10)
    low = offset(-W - 3.6)
    for k, (i, t, s) in enumerate(((0, 0.45, 1.5), (0, 0.6, 0.9), (1, 0.72, 1.1), (1, 0.85, 1.8), (2, 0.2, 1.0), (2, 0.5, 2.2), (2, 0.75, 1.2),
                                   (3, 0.4, 1.9), (4, 0.3, 1.3), (4, 0.55, 2.0))):
        p = low[i].lerp(low[i + 1], t)
        boulder(('skala', 'skala3', 'skala2')[k % 3], (p.x, p.y, s * 0.35), (s * 1.35, s, s * 0.95), 900 + k, 0.3)
    for i, (l, q) in enumerate(((13.0, 0.3), (55.0, 0.5), (78.0, 0.9))):
        p = at(l, 0)
        bone_stake((p.x, p.y, height(l)), q, 300 + i)
    for k in range(12):
        l = rr.uniform(4, total - 6)
        i = max(i for i in range(len(cuts) - 1) if cuts[i] <= l)
        if l - cuts[i] < 0.9 or cuts[i + 1] - l < 0.9:
            l = (cuts[i] + cuts[i + 1]) / 2
        p = at(l, 2).lerp(at(l, 3), rr.random())
        feather((p.x, p.y, min(height((cuts[i] + cuts[i + 1]) / 2) + 0.06, PTOP + 0.42) + 0.08), rr.uniform(0, 6.28), rr.uniform(1.0, 1.6),
                rr.choice(('pioro', 'pioro2', 'pioro3')))


def fissures():
    """cracks drawn down the faces of the thick beds and the spires"""
    global GROUP
    rr = random.Random(57)
    for g in sorted(BM):
        if not (g.startswith('iglica_') or g in ('plaskowyz', 'rampa')):
            continue
        GROUP = g
        v, f = [], []
        for m, b in BM[g].items():
            if m.startswith('skala'):
                for q in b.faces:
                    f.append([len(v) + i for i in range(len(q.verts))])
                    v += [p.co.copy() for p in q.verts]
        tree = BVHTree.FromPolygons(v, f)
        if g.startswith('iglica_'):
            if g[7:] in ('9', '10', '11', '12'):
                continue
            lo, hi = Vector([min(p[i] for p in v) for i in range(3)]), Vector([max(p[i] for p in v) for i in range(3)])
            c = (lo + hi) / 2
            for k in range(5):
                a = -math.pi / 2 + (k % 3 - 1) * 0.8 + rr.uniform(-0.45, 0.45)
                o = Vector((math.cos(a), math.sin(a), 0))
                z = lo.z + (hi.z - lo.z) * (0.9, 0.55, 0.72, 0.38, 0.8, 0.3, 0.5)[k]
                K.fissure('rysa', tree, Vector((c.x, c.y, z)) + o * 9, -o, (0, 0, -1), (hi.z - lo.z) * rr.uniform(0.12, 0.26), 1000 + k, rr.uniform(0.10, 0.18), 5, 0.5)
            continue
        line = [(Vector((x, y, 0)), None) for x, y in outline(5.5)] if g == 'plaskowyz' else [(p, None) for p in offset(-RAMP_W / 2 - 1.5)]
        for k in range(16 if g == 'plaskowyz' else 12):
            i = rr.randrange(len(line) - 1)
            p, q = line[i][0], line[i + 1][0]
            d = (q - p)
            d.z = 0
            o = Vector((d.y, -d.x, 0)).normalized()
            s0 = p.lerp(q, rr.random())
            zt = rr.choice((2.3, 6.9, 11.0))
            K.fissure('rysa', tree, Vector((s0.x, s0.y, zt)), -o, (0, 0, -1), rr.uniform(1.8, 2.9), 1100 + k, 0.16, 4, 0.3)


def bone_stake(c, yaw, seed):
    """A harpy's mark at the path's edge: a great rib stood in the rock, bound with cloth, long feathers at its tip."""
    rr = random.Random(seed)
    x, y, z = c
    h = rr.uniform(4.6, 5.6)
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    p = Vector((x, y, z - 0.6))
    pts = [p, p + Vector((0, 0, h * 0.4)) - d * 0.35, p + Vector((0, 0, h * 0.75)) - d * 0.2, p + Vector((0, 0, h)) + d * 0.7]
    K.tube('kosc', pts, [0.3, 0.27, 0.2, 0.05], 5)
    q = pts[1].lerp(pts[2], 0.7)
    cyl('szmata_r' if seed % 2 else 'szmata_n', tuple(q - Vector((0, 0, 0.3))), 0.33, 0.6, 6, 0.3)
    for k in range(5):
        feather(tuple(q + Vector((0, 0, 0.1 + 0.1 * k))), yaw + math.pi * 0.5 + (k - 2) * 0.55, rr.uniform(1.6, 2.3),
                ('pioro', 'pioro2', 'pioro3')[k % 3], pitch=rr.uniform(0.5, 1.1), roll=0.3)


# ---------------------------------------------------------------- the frozen waterfall and the pool
def waterfall():
    global GROUP
    GROUP = 'wodospad'
    rr = random.Random(77)
    # the cliff it falls over: beds of blocks up to the lip, grown into the spire behind
    top = 24.5
    zs = [-0.8, 2.6, 4.2, 7.4, 8.6, 12.4, 13.6, 17.6, 18.8, 22.4, top]
    for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
        o = (0.9, -0.1)[k % 2] - 0.9 * z0 / top
        bed([(-45.4 + o, -7.6 + 0.10 * z0), (-45.4 + o, 0.5), (-45.4 + o, 10.6 - 0.10 * z0)], z0, z1, rr, k, depth=7.2, back=True,
            snow=0.9 if k % 2 == 0 else 0.0)
    # frozen cascade: bulging ice columns from the lip down to the pool
    for k in range(9):
        y = -4.4 + k * 1.45 + rr.uniform(-0.35, 0.35)
        r = rr.uniform(0.85, 1.35)
        short = k in (1, 4, 7)          # ends in the air, a great icicle
        zs_ = (top + 0.35, top - 0.6, top - 5, top - 10.5, 8.5, 3.0, -0.3)
        xs_ = (-46.0, -44.3, -43.7, -43.2, -42.6, -41.6, -40.2)
        rad = [0.55, 0.9, rr.uniform(0.8, 1.25), rr.uniform(0.9, 1.45), rr.uniform(0.9, 1.3), rr.uniform(1.3, 1.7), rr.uniform(1.9, 2.5)]
        if short:
            n = rr.choice((4, 5))
            zs_, xs_, rad = zs_[:n], xs_[:n], rad[:n - 1] + [0.03]
        rings = []
        for x, z, q in zip(xs_, zs_, rad):
            dy, dx = rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25) + (0.8 if short else 0)
            rings.append([(x + dx + r * q * 0.8 * math.cos(t), y + dy + r * q * math.sin(t), z)
                          for t in [2 * math.pi * (i + 0.5 * (k % 2)) / 6 for i in range(6)]])
        rings.reverse()
        K.loft('lod' if k % 3 else 'lod2', rings, top='snieg')
    # the darker sheet behind (water still visible behind the ice)
    hull('lod2', [(-45.6, -4.4, top - 0.4), (-45.6, 8.0, top - 0.4), (-44.0, -4.6, 0.0), (-44.0, 8.2, 0.0),
                  (-46.6, -4.4, top - 1.5), (-46.6, 8.0, top - 1.5), (-46.0, -4.6, 0.0), (-46.0, 8.2, 0.0)])
    # icicle fringe under the lip
    for k in range(10):
        icicle((-43.4 + rr.uniform(-0.3, 0.3), -4.0 + k * 1.2), top - 1.6, rr.uniform(1.0, 3.2), 0.32)
    # the iced pool
    cx, cy = -33.0, 2.0
    hull('lod', [(cx + 9.0 * math.cos(t) * rr.uniform(0.9, 1.05), cy + 7.5 * math.sin(t) * rr.uniform(0.9, 1.05), z)
                 for t in [2 * math.pi * k / 14 for k in range(14)] for z in (-0.2, 0.18)])
    for k in range(5):       # darker cracks / thin ice
        a = rr.uniform(0, 6.28)
        p0 = Vector((cx + rr.uniform(-4, 4), cy + rr.uniform(-3, 3), 0.19))
        p1 = p0 + Vector((math.cos(a), math.sin(a), 0)) * rr.uniform(3, 5)
        hull('lod2', [p0 + Vector((0, 0.12, 0)), p0 - Vector((0, 0.12, 0)), p1, p1 + Vector((0, 0, 0.03)),
                      p0 + Vector((0, 0, 0.03))])
    # snow rim with ice chunks, crystals
    for k in range(12):
        t = 2 * math.pi * k / 12 + rr.uniform(-0.1, 0.1)
        if 2.3 < t < 4.1:
            continue        # the cascade side
        drift((cx + 9.6 * math.cos(t), cy + 8.0 * math.sin(t), 0.0), 2.6, 1.5, 0.8, 780 + k, t)
    for k in range(6):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(3, 6)
        rock('lod' if k % 2 else 'lod2', (cx + d * math.cos(a), cy + d * 0.8 * math.sin(a), 0.4),
             (rr.uniform(0.8, 1.5), rr.uniform(0.6, 1.1), rr.uniform(0.5, 1.0)), 820 + k, 8)
    crystal((-39.0, -4.0, 0.2), 3.6, 81)
    crystal((-38.5, 8.6, 0.2), 2.8, 82)
    crystal((-26.0, 6.8, 0.2), 2.2, 83, light=False)


# ---------------------------------------------------------------- base: skeletons, ground nests, boulders, hunters
def base_props():
    global GROUP
    GROUP = 'kosci'
    # (the plaza (-7.5, -37.4, r 18.5) and the Elite's circle (25, -35, r 14) stay free)
    K.ribs((12.5, -51.0, 0.0), 0.16, 9.5, 5.4, 91, ('kosc', 'kosc2', 'kosc'), pairs=6, broken=(), char=False)
    skull((20.4, -50.8, 0.05), 1.75, 1.45)
    bone_pile((-17.0, -23.2, 0.0), 5, 92)
    bone_pile((3.0, 27.0, PTOP + 0.5), 4, 94, 1.2)
    GROUP = 'piora'
    rr = random.Random(97)
    # feathers scattered over the base and the plateau (they fall when the harpies dive)
    for k in range(44):
        if k < 24:
            x, y, z = rr.uniform(-44, 44), rr.uniform(-54, -20), 0.03
        else:
            x, y, z = rr.uniform(-19, 19), rr.uniform(-1, 30), PTOP + 0.58
        if near_ramp(x, y, 4.0):
            continue
        feather((x, y, z), rr.uniform(0, 6.28), rr.uniform(1.0, 2.2), rr.choice(('pioro', 'pioro', 'pioro2', 'pioro3')),
                pitch=-0.03, roll=rr.uniform(-0.05, 0.05))
    GROUP = 'rekwizyty'
    # boulders with snow round the edge of the base (the middle stays open)
    for k, (x, y, s) in enumerate(((-41, -53, 2.4), (-21, -57, 1.6), (25, -57.5, 2.0), (30, -52, 1.5), (37.6, -20.8, 2.3),
                                   (-46, -22, 2.2), (-52, -30, 1.6), (56, -26, 2.0), (24, -18.0, 1.2), (-4, -58, 1.3),
                                   (-24.5, -20.8, 1.1))):
        boulder(('skala', 'skala2', 'skala3')[k % 3], (x, y, s * 0.35), (s * 1.4, s * 1.1, s), 1000 + k)
    for k, (x, y) in enumerate(((-40, -34), (36, -54), (50, -38), (38, -6))):
        drift((x, y, 0.0), rr.uniform(3, 5), rr.uniform(2, 3), rr.uniform(0.7, 1.1), 1100 + k)
    # the Elite's place: snow trampled down where the matriarch lands, and the furrows of her claws round its rim
    K.scorch((25.0, -36.0, 0.0), 5.2, 1501, 'sciezka', None, 1.4, 0.4)
    K.scorch((-13.0, -42.0, 0.0), 3.8, 1502, 'sciezka', None, 1.5, -0.3)
    for k, (x, y, a, L, n) in enumerate(((17.5, -41.5, 0.9, 5.5, 4), (33.5, -40.0, 2.1, 5.0, 3), (31.0, -27.5, 0.2, 5.5, 4),
                                         (17.0, -29.0, -0.7, 4.5, 3), (-1.0, -46.5, 0.5, 5.0, 3))):
        K.claws((x, y, 0.0), a, L, 1510 + k, 'skala_c', 'snieg', n, 1.05)
    # hunters' leftovers at the ramp foot: a lantern post (the only warm light), a warning totem, a broken spear, a
    # round shield in the snow
    lx, ly = -42.0, -22.0
    # (the lantern stands on its post's head: an arm with a thing hung from it looks like a gallows)
    pole('drewno', (lx, ly, -0.5), (lx, ly, 5.0), 0.26, 5, 0.2)
    for a in (0.6, 2.7, 4.8):
        pole('drewno', (lx + 0.95 * math.cos(a), ly + 0.95 * math.sin(a), -0.2), (lx, ly, 1.7), 0.12, 4)
    cyl('metal', (lx, ly, 4.95), 0.55, 0.16, 6)
    cyl('okno', (lx, ly, 5.1), 0.36, 0.95, 6)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        box('metal', (lx + 0.42 * math.cos(a), ly + 0.42 * math.sin(a), 5.55), (0.1, 0.1, 1.0), (0, 0, a))
    cyl('metal', (lx, ly, 6.03), 0.6, 0.5, 6, 0.0)
    LIGHTS.append(((lx, ly - 1.2, 5.6), 260, (1.0, 0.62, 0.3)))
    # the harpies' warning: a goat's skull on a cairn, feathers stood between its stones
    tx, ty = -31.0, -24.5
    for k, (dx, dy, dz, q) in enumerate(((-0.9, 0.2, 0.4, 1.1), (0.8, 0.5, 0.4, 1.0), (0.1, -0.7, 0.4, 1.0), (0.0, 0.1, 1.35, 0.95), (0.1, 0.0, 2.1, 0.7))):
        boulder(('skala', 'skala3', 'skala2')[k % 3], (tx + dx, ty + dy, dz), (q * 1.15, q, q * 0.75), 1210 + k, 0.0, 10)
    skull((tx + 0.1, ty - 0.1, 2.5), 0.3, 1.25)
    for k in range(4):
        a = k * 1.5 + 1.2
        feather((tx + 0.5 * math.cos(a), ty + 0.5 * math.sin(a), 1.7), a, 2.3, ('pioro', 'pioro2', 'pioro3')[k % 3], pitch=-0.95, roll=0.3)
    pole('drewno', (-34.0, -28.0, 0.1), (-31.0, -26.8, 0.55), 0.09, 4)
    pole('drewno', (-30.6, -27.6, 0.3), (-29.0, -29.5, 1.4), 0.09, 4)
    hull('metal', [(-29.0, -29.5, 1.4), (-28.6, -30.0, 2.3), (-29.25, -29.9, 1.5), (-28.75, -29.1, 1.5)])
    cyl('drewno', (-36.5, -30.0, 0.35), 1.2, 0.18, 8, rot=(0.35, 0.1, 0))
    cyl('metal', (-36.5, -30.08, 0.5), 0.35, 0.18, 6, rot=(0.35, 0.1, 0))
    # loose gold dropped by a harpy on the base
    coins((4.0, -23.5, 0.0), 0.8, 1300, 6)
    goblet((-18.0, -30.0, 0.0), 1.0, 'srebro', tip=1.4)
    # ice crystals at a few spire feet
    crystal((44.0, 10.0, 0.2), 3.0, 1301)
    crystal((-44.0, -40.0, 0.2), 2.4, 1302, light=False)
    crystal((40.0, -44.0, 0.2), 2.6, 1303, light=False)


# ---------------------------------------------------------------- the whole layout
NESTS = []


def layout():
    plateau()
    ramp()
    waterfall()
    # spires: (name, x, y, h, r0, seed, kwargs)
    t1 = spire('iglica_1', 2.0, 50.0, 46.0, 11.0, 1, rtop=5.2, lean=(0.0, -2.5))       # the tallest, behind the plateau
    t2 = spire('iglica_2', -36.0, 36.0, 35.0, 9.5, 2, rtop=4.8, lean=(1.5, 0.0))
    t3 = spire('iglica_3', 38.0, 36.0, 41.0, 9.5, 3, rtop=4.8, lean=(-2.0, 0.0))
    spire('iglica_4', -55.0, 2.0, 36.0, 11.5, 4, rtop=3.2, pointed=True, lean=(1.0, 0.0))  # the waterfall cliff
    t5 = spire('iglica_5', 53.0, 4.0, 30.0, 9.0, 5, rtop=4.2, lean=(-1.5, 0.0))
    t6 = spire('iglica_6', -50.0, -46.0, 25.0, 8.0, 6, rtop=3.8, lean=(1.5, 1.5))
    spire('iglica_7', 52.0, -48.0, 28.0, 8.0, 7, rtop=2.6, pointed=True, lean=(-1.5, 1.5))
    t8 = spire('iglica_8', 15.0, 27.0, 22.0, 5.5, 8, rtop=3.6, z0=PTOP, lean=(0.5, 0.0))   # on the plateau
    spire('iglica_9', -18.0, 52.0, 34.0, 7.0, 9, rtop=2.2, pointed=True)
    spire('iglica_10', 26.0, 56.0, 30.0, 6.5, 10, rtop=2.0, pointed=True)
    spire('iglica_11', -58.0, -22.0, 20.0, 6.0, 11, rtop=1.8, pointed=True)
    spire('iglica_12', 60.0, -22.0, 18.0, 5.5, 12, rtop=1.8, pointed=True)
    # an arch from spire 2 to spire 1, with a nest on top
    ta = arch('luk', (-31.0, 38.0, 24.0), (-3.0, 46.0, 30.0), 35.0, 3.8, 13)
    # narrow ledges with nests and perches
    l1 = ledge('polka_1', (47.0, -46.0, 15.0), math.radians(110), 6.0, 4.5, 21)
    l2 = ledge('polka_2', (-49.0, 9.0, 17.0), math.radians(-70), 5.0, 3.5, 22)
    ledge('polka_3', (31.0, 31.0, 22.0), math.radians(220), 5.0, 3.5, 23)
    ledge('polka_4', (-29.5, 31.0, 17.0), math.radians(140), 5.0, 3.5, 24)
    l5 = ledge('polka_5', (8.0, 41.5, 24.0), math.radians(165), 6.5, 4.0, 25)
    ledge('polka_6', (47.0, 0.0, 20.0), math.radians(80), 5.0, 3.2, 26)
    # nests
    nest('gniazdo_matki', (-6.0, 23.0, PTOP + 0.45), 8.0, 101, eggs=3, loot=3, bones=4, rags=4, strands=5, under=0.2,
         banner=True)
    nest('gniazdo_iglica_1', t1, 5.6, 102, eggs=1, loot=0, bones=3, rags=2, strands=3)
    nest('gniazdo_iglica_2', t2, 5.0, 103, eggs=1, loot=0, bones=2, rags=2, strands=3)
    nest('gniazdo_iglica_3', t3, 5.2, 104, eggs=1, loot=0, bones=3, rags=3, strands=3)
    nest('gniazdo_iglica_5', t5, 4.6, 105, eggs=1, loot=0, bones=2, rags=2, strands=3)
    nest('gniazdo_iglica_6', t6, 4.2, 106, eggs=1, loot=1, bones=2, rags=2, strands=3)
    nest('gniazdo_iglica_8', t8, 4.0, 107, eggs=1, loot=0, bones=2, rags=1, strands=3)
    nest('gniazdo_luk', tuple(ta), 3.6, 108, eggs=0, loot=1, bones=1, rags=2, strands=3)
    nest('gniazdo_polka_1', l1, 3.0, 109, eggs=1, loot=0, bones=1, rags=1, strands=3, under=0.4)
    nest('gniazdo_polka_5', l5, 3.0, 110, eggs=0, loot=1, bones=1, rags=1, strands=3, under=0.4)
    nest('gniazdo_dol', (-31.5, -44.0, 0.0), 5.4, 111, eggs=2, loot=2, bones=3, rags=3, under=0.2, strands=5)
    nest('gniazdo_plaskowyz', (14.5, 4.0, PTOP + 0.45), 4.2, 112, eggs=0, loot=2, bones=2, rags=2, under=0.2, strands=5)
    base_props()
    fissures()


# ---------------------------------------------------------------- render-only context
def pine(x, y, z, h, seed):
    rr = random.Random(seed)
    cyl('c_trunk', (x, y, z - 0.5), h * 0.05, h * 0.3, 5)
    for k in range(3):
        zz = z + h * (0.18 + 0.26 * k)
        r = h * (0.32 - 0.08 * k)
        cyl('c_pine' if k % 2 else 'c_pine2', (x, y, zz), r, h * 0.42, 7, 0.0, rot=(0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, zz + h * 0.2), r * 0.55, h * 0.12, 7, r * 0.25, rot=(0, 0, rr.uniform(0, 3)))


def harpy(c, yaw, pitch, span, seed, flap=0.3):
    """A harpy silhouette (render only): body, head, wings with feathered trailing edge, tail."""
    rr = random.Random(seed)
    M = mtx(c, (pitch, 0, yaw))
    P = lambda x, y, z: tuple(M @ Vector((x, y, z)))
    s = span / 10.0
    hull('c_harpy', [P(dx * s, dy * s, dz * s) for dx in (-0.45, 0.45) for dy in (-1.6, 1.2) for dz in (-0.4, 0.4)]
         + [P(0, 2.0 * s, 0.2 * s)])
    hull('c_harpy2', [P(dx * s, 2.1 * s + dy * s, 0.3 * s + dz * s) for dx in (-0.35, 0.35) for dy in (-0.3, 0.5)
                      for dz in (-0.3, 0.35)])
    for side in (-1, 1):
        # inner wing raised by flap, outer hand angled down; ragged primaries on the trailing edge
        wing = [(0.3, 0.7), (2.4, 0.9), (4.6, 0.3), (6.2, -0.6), (5.4, -1.1), (5.7, -1.7), (4.6, -1.5), (4.6, -2.3),
                (3.6, -1.7), (3.2, -2.4), (2.4, -1.5), (1.6, -2.0), (0.9, -1.3), (0.3, -1.0)]

        def wz(wx):
            return (min(wx, 2.4) * flap - max(0.0, wx - 2.4) * 0.35) * s
        b = bm('c_harpy')
        f1 = [b.verts.new(P(side * wx * s, wy * s, wz(wx))) for wx, wy in wing]
        f2 = [b.verts.new(P(side * wx * s, wy * s, wz(wx) - 0.06)) for wx, wy in wing]
        b.faces.new(f1 if side > 0 else list(reversed(f1)))
        b.faces.new(list(reversed(f2)) if side > 0 else f2)
    tail = [(-0.4, -1.5), (0.4, -1.5), (1.0, -3.1), (0.45, -2.8), (0.0, -3.3), (-0.45, -2.8), (-1.0, -3.1)]
    b = bm('c_harpy')
    b.faces.new([b.verts.new(P(tx * s, ty * s, 0)) for tx, ty in tail])
    b.faces.new(list(reversed([b.verts.new(P(tx * s, ty * s, -0.05)) for tx, ty in tail])))
    # long hair streaming back from the head
    hull('c_harpy', [P(dx * s, 2.0 * s, 0.5 * s) for dx in (-0.3, 0.3)] + [P(0, 0.6 * s, 0.25 * s), P(0, 1.0 * s, 0.6 * s)])


def figure(fx, fy, z0, yaw=0.0):
    R = Euler((0, 0, yaw)).to_matrix()
    C = Vector((fx, fy, z0))

    def bx(m, x0, x1, y0, y1, z_0, z_1):
        # (a player of 5 studs in the game's scale of the model, 1.3)
        hull('c_red', [C + R @ (Vector((x, y, z)) / 1.3) for x in (x0, x1) for y in (y0, y1) for z in (z_0, z_1)])
    bx('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
    bx('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
    bx('c_man2', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
    bx('c_man2', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
    bx('c_man2', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
    bx('c_man', -0.4, 0.4, -0.4, 0.4, 4.0, 5.0)


def context_scene():
    global GROUP
    GROUP = 'ctx'
    rr = random.Random(7)
    boxr('c_snow', -1200, 1200, -1200, 1200, -1.0, -0.02)
    # soft snow swells round the site
    for k in range(40):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(75, 220)
        x, y = d * math.cos(a), d * math.sin(a)
        if abs(x) < 14 and y < 0:
            continue
        rock('c_snow2' if k % 3 == 0 else 'c_snow', (x, y, -1.0), (rr.uniform(14, 30), rr.uniform(10, 22), rr.uniform(2, 6)),
             3000 + k, 14, flat=0.05)
    # the road (trodden snow) coming in from -Y to the ramp foot
    pts = [(-2, -420), (-2, -160)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = Vector((x1 - x0, y1 - y0, 0)).normalized()
        sd = Vector((-d.y, d.x, 0)) * 3.6
        hull('c_road', [Vector((x0, y0, z)) + sd * s for s in (-1, 1) for z in (-0.02, 0.02)]
             + [Vector((x1, y1, z)) + sd * s for s in (-1, 1) for z in (-0.02, 0.02)])
    # rocks and pines beyond the site
    for k in range(70):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(78, 260)
        x, y = d * math.cos(a), d * math.sin(a)
        if (y < -40 and abs(x) < 40) or (y < 0 and abs(x + 10) < 18):
            continue
        if k % 3 == 0:
            s = rr.uniform(2, 6)
            rock('c_rock' if k % 2 else 'c_rock2', (x, y, s * 0.3), (s * 1.3, s, s), 3100 + k, 10)
        else:
            pine(x, y, 0, rr.uniform(9, 16), 3200 + k)
    # far peaks all round (the Frostpeak range), snowy tops
    for k in range(16):
        a = 2 * math.pi * k / 16 + rr.uniform(-0.1, 0.1)
        if -2.2 < a - math.pi * 1.5 < 2.2 and False:
            continue
        d = rr.uniform(700, 1000)
        x, y = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(220, 420) * (0.6 if y < -300 else 1.0)
        r = h * rr.uniform(0.7, 0.95)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 6, 0.0, rot=(0, 0, rr.uniform(0, 3)))
        cyl('c_farsnow', (x, y, h * 0.62 - 5), r * 0.38 * 1.03, h * 0.38 + 1, 6, 0.0, rot=(0, 0, rr.uniform(0, 3)))
    # harpies circling the spires and one diving at the plateau
    for k, (c, yaw, pitch, span) in enumerate((((-10.0, 40.0, 56.0), 0.6, 0.1, 9.0),
                                                ((30.0, 22.0, 48.0), 2.3, -0.1, 8.5),
                                                ((-30.0, 10.0, 44.0), -0.8, 0.15, 8.0),
                                                ((-3.0, 15.0, 33.0), 2.6, -0.6, 8.0),
                                                ((44.0, -20.0, 38.0), 1.9, 0.0, 7.5),
                                                ((-22.0, -14.0, 22.0), 2.6, -0.5, 8.5))):
        harpy(c, yaw, pitch, span, 4000 + k, flap=0.25 if k % 2 else -0.1)
    # 5-stud figures: at the ramp foot (scale in shot 1), on the plateau (shot 3), on the base
    figure(-2.0, -72.0, 0.0, 0.1)
    figure(1.0, 11.0, PTOP + 0.55, 0.5)
    figure(25.0, -35.0, 0.0, 1.2)
    figure(4.0, -13.2, 6.2, 1.4)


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
                nf.smooth = mname in SMOOTH
            except ValueError:
                pass
        b.free()
    xs = [v.co.x for v in out.verts]
    ys = [v.co.y for v in out.verts]
    zs = [v.co.z for v in out.verts]
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(0.0, min(zs)))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('harpie_' if g != 'ctx' else 'ctx_') + g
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
    ramp_ = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp_.inputs[0])
    nt.links.new(ramp_.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp_.color_ramp
    stops = [(0.0, '#D6936C'), (0.08, '#A68CA0'), (0.22, '#55628C'), (0.4, '#2A3560'), (1.0, '#141B33')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.0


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
    sc.view_settings.exposure = float(arg('--exp', '0.4'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.2
    sun.data.color = (1.0, 0.6, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(70), 0, math.radians(-38)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.8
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
        ((-4.0, -98.0, 13.0), (0.0, 4.0, 14.0), 22, 'PERSP'),                # (1) the way in
        ((9.0, 3.0, PTOP + 6.5), (-7.0, 27.0, PTOP + 6.0), 18, 'PERSP'),    # (2) the mother's nest on the plateau
        ((44.0, -40.0, 8.0), (0.0, -26.0, 6.0), 18, 'PERSP'),               # (3) the Elite's place
        ((52.0, -90.0, 70.0), (0.0, 0.0, 6.0), 26, 'PERSP'),                # (4) from above
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        cam.data.lens = lens
        look_at(cam, tgt)
        sc.render.resolution_x, sc.render.resolution_y = (1280, 800) if i == 1 else (1000, 660)
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    layout()
    sc = bpy.context.scene
    model = bpy.data.collections.new('skaly_harpii')
    sc.collection.children.link(model)
    objs = [build_group(g, BM[g], model) for g in sorted(BM) if g != 'ctx']
    bpy.context.view_layer.update()
    n = tris(objs)
    vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    bb0 = [round(min(v[i] for v in vs), 1) for i in range(3)]
    bb1 = [round(max(v[i] for v in vs), 1) for i in range(3)]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', bb0, bb1, 'LIGHTS', len(LIGHTS))
    print('PER_OBJ', sorted(((tris([o]), o.name) for o in objs), reverse=True))
    with open(os.path.join(HERE, 'stats.txt'), 'w') as fh:
        fh.write('tris=%d objects=%d bbox=%s..%s size=%.1fx%.1fx%.1f\n' % (
            n, len(objs), bb0, bb1, bb1[0] - bb0[0], bb1[1] - bb0[1], bb1[2] - bb0[2]))
    # 1-stud marker cube at the scene origin (the frame for Import 3D / sort_imports)
    me = bpy.data.meshes.new('world_harpy_rocks_01__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    me.materials.append(material('ref'))
    ref = bpy.data.objects.new('world_harpy_rocks_01__ref', me)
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
