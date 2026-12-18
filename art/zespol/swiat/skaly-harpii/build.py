"""Skały Harpii (swiat.skaly-harpii): the harpy nesting rocks of Lodowe Szczyty (lvl 70-100), v01.

A cluster of tall stepped snowy rock spires (up to ~46 studs) around a raised central plateau (top 14.6 studs above the
base, ~46 x 36 studs of open snow). Big harpy nests woven from branches, bones and torn cloth sit on the spire tops,
on narrow ledges, on the plateau (the matriarch's nest with three giant eggs and a stolen banner) and on the base;
inside: giant eggs and stolen shiny trinkets (gold goblets, coin heaps, a crown, silver plates, gems). Feathers
everywhere, icicles under every ledge, a natural rock arch with a nest between two back spires, a frozen waterfall
falling into an iced-over pool, prey skeletons and bone piles (bones only, no blood) and a winding ramp path with
bone stakes and rag strips that climbs from the base along the plateau's front and right side up onto the plateau.
Wide open snowy floor at the base (front, -Y) and on the plateau for the harpy packs that dive from the spires.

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

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # rock: warm grey (as Lodowa Straznica), three tones so the stacked tiers read
    'skala': '#6A6560', 'skala2': '#56524E', 'skala3': '#7E7872', 'skala_c': '#433F3C',
    'snieg': '#E4EAF1', 'sciezka': '#C2C8D0', 'lod': '#A9D6EA', 'lod2': '#6EA7C4', 'lod_blask': '#7FE8FF',
    # nests: branches, twigs, straw lining
    'galaz': '#4E3C2C', 'galaz2': '#6E5438', 'galaz3': '#3A2E24', 'slomka': '#9C8458',
    # bones, horn, eggs
    'kosc': '#DCD0B4', 'kosc2': '#B8AA8C', 'rog': '#5E5246', 'oczodol': '#18161A', 'jajo': '#C9D6DA', 'jajo_c': '#6F8288',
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
       'c_farsnow': '#C8D2E4', 'c_man': '#3C4560', 'c_man2': '#7A4A2E', 'c_harpy': '#2E2C3A', 'c_harpy2': '#4A4458'}
ALLPAL = dict(PAL, **CTX, ref='#FF00FF')

GROUP = 'rekwizyty'
BM = {}
LIGHTS = []   # (position, watts, colour)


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
    """A long feather: a flat 4-point vane (thin hull) with the quill end at c, pointing along local +X."""
    w = L * 0.16
    t = 0.05
    out = [(0, 0), (L * 0.3, w), (L, 0.0), (L * 0.55, -w * 0.9)]
    M = mtx(c, (roll, pitch, yaw))
    hull(m, [(x, y, z) for x, y in out for z in (-t, t)], M)


def bone(a, b_, r, m='kosc'):
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a)
    tube(m, [a + d * 0.06, a + d * 0.5, b_ - d * 0.06], [r * 0.85, r * 0.7, r * 0.85], 4)
    for p in (a, b_):
        rock(m, p, (r * 1.6, r * 1.6, r * 1.4), int(p.x * 13 + p.y * 7) & 0xffff, 7)


def skull(c, yaw, s=1.0, horns=True):
    """A horned mountain-goat skull (prey of the harpies): cranium, snout, dark sockets, curled horns."""
    R = Euler((0, 0, yaw)).to_matrix()
    C = Vector(c)
    P = lambda x, y, z: C + R @ Vector((x * s, y * s, z * s))
    hull('kosc', [P(x, y, z) for x in (-0.55, 0.55) for y in (-0.35, 0.45) for z in (0.0, 0.85)]
         + [P(0, 0.05, 1.05), P(0, 0.6, 0.5)])
    hull('kosc', [P(x, y, z) for x in (-0.28, 0.28) for y in (-0.35, -1.45) for z in (0.05, 0.5)] + [P(0, -1.5, 0.25)])
    for sx in (-1, 1):
        hull('oczodol', [P(sx * 0.46 + dx, -0.38 + dy, 0.55 + dz) for dx in (-0.13, 0.13) for dy in (-0.05, 0.12)
                         for dz in (-0.11, 0.11)])
    if horns:
        for sx in (-1, 1):
            pts = [P(sx * 0.35, 0.25, 0.85), P(sx * 0.9, 0.7, 1.25), P(sx * 1.35, 1.05, 0.9), P(sx * 1.3, 0.75, 0.35),
                   P(sx * 1.05, 0.35, 0.3)]
            tube('rog', pts, [0.24 * s, 0.2 * s, 0.15 * s, 0.09 * s, 0.0], 5)


def ribcage(c, yaw, L, seed, s=1.0):
    """A large prey skeleton lying on its side in the snow: spine, arched ribs, skull, scattered leg bones."""
    rr = random.Random(seed)
    R = Euler((0, 0, yaw)).to_matrix()
    C = Vector(c)
    P = lambda x, y, z: C + R @ Vector((x, y, z))
    sp = [P(-L / 2 + L * i / 6, 0, 2.0 * s + 0.6 * math.sin(math.pi * i / 6) * s) for i in range(7)]
    tube('kosc', sp, [0.4 * s] * 7, 5)
    for i in range(1, 6):
        q = sp[i]
        for side in (-1, 1):
            if side == 1 and i == 4:
                continue     # one broken rib
            h = q.z - C.z
            ribs = [q, q + R @ Vector((0.2, side * 1.3 * s, h * 0.1)), q + R @ Vector((0.4, side * 1.9 * s, -h * 0.45)),
                    q + R @ Vector((0.5, side * 1.6 * s, -h * 0.95))]
            tube('kosc', ribs, [0.22 * s, 0.2 * s, 0.17 * s, 0.12 * s], 4)
        # vertebra spikes
        pole('kosc2', q, q + Vector((0, 0, 0.9 * s)), 0.16 * s, 3, 0.04)
    skull(P(-L / 2 - 1.6 * s, 0.4, 0.05), yaw + math.pi / 2 + 0.3, 1.25 * s)
    for k in range(4):
        a = P(rr.uniform(-L / 2, L / 2), rr.choice((-1, 1)) * rr.uniform(2.6, 4.2) * s, 0.25)
        an = rr.uniform(0, 6.28)
        bone(a, a + Vector((math.cos(an), math.sin(an), 0.05)) * rr.uniform(2.2, 3.2) * s, 0.2 * s)


def bone_pile(c, n, seed, spread=1.6):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = Vector((x + rr.uniform(-spread, spread), y + rr.uniform(-spread, spread), z + 0.2 + 0.15 * (k % 3)))
        an = rr.uniform(0, 6.28)
        bone(a, a + Vector((math.cos(an), math.sin(an), rr.uniform(-0.1, 0.25))) * rr.uniform(1.2, 2.4),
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


def egg(c, h, seed, tilt=(0.0, 0.0)):
    """A giant egg (pale ice-blue, dark speckles), h studs tall, bottom at c."""
    rr = random.Random(seed)
    r = h * 0.36
    M = mtx(c, (tilt[0], tilt[1], rr.uniform(0, 6)))
    pts = [(0, 0, 0.0), (0, 0, h)]
    for zf, rf in ((0.12, 0.72), (0.38, 1.0), (0.66, 0.9), (0.88, 0.55)):
        for k in range(8):
            a = 2 * math.pi * (k + 0.5 * (zf > 0.5)) / 8
            pts.append((r * rf * math.cos(a), r * rf * math.sin(a), h * zf))
    hull('jajo', pts, M)
    for k in range(5):
        zf = rr.uniform(0.3, 0.8)
        rf = (1.0 if zf < 0.66 else 0.88) * 1.0
        a = rr.uniform(0, 6.28)
        p = M @ Vector((r * rf * math.cos(a) * 1.0, r * rf * math.sin(a), h * zf))
        n = (M.to_3x3() @ Vector((math.cos(a), math.sin(a), 0))).normalized()
        rock('jajo_c', tuple(p + n * 0.02), (0.22 * h / 3, 0.22 * h / 3, 0.08), seed * 7 + k, 6,
             rot=n.to_track_quat('Z', 'Y').to_euler())


# ---------------------------------------------------------------- the nest
def nest(name, c, r, seed, eggs=0, loot=1, bones=2, rags=2, layers=3, under=1.0, banner=False):
    """A big harpy nest: rings of crossing branches round a straw floor, sticks poking out, bones woven in, torn cloth
    strips hanging over the rim, feathers stuck in the rim; eggs and stolen trinkets inside. c = floor centre."""
    global GROUP
    GROUP = name
    rr = random.Random(seed)
    x, y, z = c
    th = 0.26 * (r / 5) ** 0.5 + 0.08
    # underside mass (seen from below on spire tops) and the straw floor
    hull('galaz3', [(x + r * 0.95 * math.cos(a), y + r * 0.95 * math.sin(a), z + 0.3) for a in
                    [2 * math.pi * k / 10 for k in range(10)]]
         + [(x + r * 0.45 * math.cos(a), y + r * 0.45 * math.sin(a), z - 0.9 * under) for a in
            [2 * math.pi * (k + 0.5) / 7 for k in range(7)]])
    hull('slomka', [(x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), z + 0.3) for a in
                    [2 * math.pi * k / 10 for k in range(10)]] + [(x, y, z + 0.6)])
    wall = r * 0.32
    for L in range(layers):
        rad = r * (0.92 + 0.06 * (L % 2))
        zz = z + 0.4 + wall * L / max(1, layers - 1)
        cnt = int(2 * math.pi * rad / 1.6)
        for k in range(cnt):
            a = 2 * math.pi * (k + rr.uniform(0, 0.6) + 0.5 * L) / cnt
            mid = Vector((x + rad * math.cos(a), y + rad * math.sin(a), zz))
            tang = Vector((-math.sin(a), math.cos(a), 0))
            rad_ = Vector((math.cos(a), math.sin(a), 0))
            ln = rr.uniform(2.6, 3.8) * (r / 5) ** 0.3
            dz = rr.uniform(-0.35, 0.35)
            p0 = mid - tang * ln / 2 + rad_ * rr.uniform(-0.3, 0.3) + Vector((0, 0, -dz))
            p1 = mid + tang * ln / 2 + rad_ * rr.uniform(-0.3, 0.3) + Vector((0, 0, dz))
            pole(rr.choice(('galaz', 'galaz', 'galaz2', 'galaz3')), p0, p1, th * rr.uniform(0.8, 1.2), 3,
                 roll=rr.uniform(0, 3))
    # sticks poking out: the messy silhouette
    for k in range(int(r * 2.2)):
        a = rr.uniform(0, 6.28)
        base = Vector((x + r * 0.75 * math.cos(a), y + r * 0.75 * math.sin(a), z + rr.uniform(0.4, wall + 0.4)))
        d = Vector((math.cos(a + rr.uniform(-0.6, 0.6)), math.sin(a + rr.uniform(-0.6, 0.6)), rr.uniform(-0.2, 0.7)))
        tip = base + d.normalized() * rr.uniform(1.6, 3.2) * (r / 5) ** 0.4
        pole(rr.choice(('galaz', 'galaz2')), base, tip, th * 0.7, 3, th * 0.3)
        if k % 3 == 0:     # a fork
            f0 = base.lerp(tip, 0.6)
            pole('galaz2', f0, f0 + Vector((-d.y, d.x, 0.6)).normalized() * 0.9, th * 0.4, 3, th * 0.15)
    rim_z = z + wall + 0.5
    # bones woven into the rim
    for k in range(bones):
        a = rr.uniform(0, 6.28)
        p = Vector((x + r * 0.95 * math.cos(a), y + r * 0.95 * math.sin(a), rim_z - 0.2))
        t = Vector((-math.sin(a), math.cos(a), 0.15))
        bone(p - t * 1.3, p + t * 1.3, 0.2)
    if bones >= 3:
        a = rr.uniform(0, 6.28)
        skull((x + r * 0.98 * math.cos(a), y + r * 0.98 * math.sin(a), rim_z - 0.3), a - math.pi / 2, 0.75)
    # torn cloth over the rim
    for k in range(rags):
        a = rr.uniform(0, 6.28)
        p = (x + (r + 0.25) * math.cos(a), y + (r + 0.25) * math.sin(a), rim_z - 0.1)
        rag(p, a + math.pi / 2, rr.uniform(1.0, 1.6), rr.uniform(1.6, 2.8),
            rr.choice(('szmata_r', 'szmata_n', 'szmata_b')), seed * 3 + k, tilt=-0.2)
    # feathers stuck in the rim and lying on the floor
    for k in range(int(r * 1.1)):
        a = rr.uniform(0, 6.28)
        p = (x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a), rim_z - 0.3)
        feather(p, a + rr.uniform(-0.4, 0.4), rr.uniform(1.4, 2.4), rr.choice(('pioro', 'pioro', 'pioro2', 'pioro3')),
                pitch=-rr.uniform(0.5, 1.1), roll=1.57)
    for k in range(int(r)):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0, r * 0.6)
        feather((x + d * math.cos(a), y + d * math.sin(a), z + 0.62), rr.uniform(0, 6.28), rr.uniform(1.0, 1.8),
                rr.choice(('pioro', 'pioro2', 'pioro3')), pitch=-0.05)
    # eggs (giant, in a cluster) and loot
    for k in range(eggs):
        a = 2 * math.pi * k / max(1, eggs) + 0.4
        d = 0.0 if eggs == 1 else r * 0.28
        egg((x + d * math.cos(a), y + d * math.sin(a), z + 0.45), rr.uniform(2.6, 3.2) * min(1.25, r / 5),
            seed * 11 + k, (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25)))
    spots = []
    for k in range(loot):
        a = rr.uniform(0, 6.28) if eggs else 2 * math.pi * k / max(1, loot)
        d = r * (0.55 if eggs else rr.uniform(0.15, 0.45))
        spots.append((x + d * math.cos(a), y + d * math.sin(a), z + 0.55))
    for k, p in enumerate(spots):
        kind = (seed + k) % 5
        if kind == 0:
            coins(p, 0.9, seed + k, 6)
            goblet((p[0] + 0.5, p[1], p[2] + 0.35), 1.0, tip=0.25)
        elif kind == 1:
            crown(p, 1.0, (0.3, 0.1, rr.uniform(0, 6)))
        elif kind == 2:
            plate(p, 0.9, (0.5, 0.2, rr.uniform(0, 6)))
            gem((p[0] + 0.7, p[1] + 0.3, p[2] + 0.1), 0.22, 'klejnot2')
        elif kind == 3:
            goblet(p, 1.1, 'srebro', tip=1.2)
            coins((p[0] - 0.6, p[1] + 0.6, p[2]), 0.6, seed + k + 50, 4)
        else:
            coins(p, 0.8, seed + k, 5)
            gem((p[0], p[1], p[2] + 0.45), 0.28, 'klejnot')
    if banner:
        # the stolen banner of the Lodowa Straznica, stuck in the rim at a slant, torn
        a = rr.uniform(2.0, 2.6)
        b0 = Vector((x + r * 0.85 * math.cos(a), y + r * 0.85 * math.sin(a), z + 0.3))
        top = b0 + Vector((-0.6, 0.5, 7.5))
        pole('drewno', b0, top, 0.18, 5)
        pole('drewno', top - Vector((1.6, -0.3, 0.3)), top + Vector((1.6, -0.3, -0.3)), 0.12, 4)
        M = mtx(tuple(top - Vector((0, 0, 0.4))), (0.06, 0.0, -0.18))
        out = [(-1.5, 0.0), (1.5, 0.0), (1.5, -3.0), (0.9, -3.6), (0.4, -2.7), (-0.3, -4.0), (-1.0, -3.1), (-1.5, -3.4)]
        prism('sztandar', out, 0.1, M)
        prism('herb', [(-1.5, -0.2), (1.5, -0.2), (1.5, -0.55), (-1.5, -0.55)], 0.16, M)
        prism('herb', [(-0.55, -1.2), (0.55, -1.2), (0.0, -2.2)], 0.16, M)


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


def snowcap(top, cen, zlift, rr, part=True, over=1.07):
    """Snow on a ring top: an arc of the ring (or all of it) pulled up towards the centre; icicles under its lip."""
    k = len(top)
    if part:
        j0 = rr.randint(0, k - 1)
        n = rr.randint(max(3, k // 2), k - 1)
        idx = [(j0 + j) % k for j in range(n)]
    else:
        idx = list(range(k))
    pts = [cen + (top[j] - cen) * over - Vector((0, 0, 0.3)) for j in idx]
    pts += [cen + (top[j] - cen) * 0.55 + Vector((0, 0, zlift)) for j in idx]
    if part:
        pts.append(cen + Vector((0, 0, zlift * 0.6)))
    hull('snieg', pts)
    for j in idx:
        if rr.random() < 0.5:
            p = cen + (top[j] - cen) * (over - 0.02)
            icicle((p.x, p.y), p.z - 0.25, rr.uniform(0.8, 2.6), rr.uniform(0.22, 0.38))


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
        hull(mats[i % len(mats)], pts + mid)
        cen = Vector((nx, ny, z + th))
        if not last:
            step = rr.random() < steps
            if step:
                snowcap(hi, cen, 0.8, rr, part=rr.random() < 0.5, over=1.1)
                lo = [cen + (p - cen) * rr.uniform(0.72, 0.84) for p in hi]
                lo = [Vector((p.x, p.y, p.z - 0.4)) for p in lo]
            else:
                lo = hi
        elif not pointed and topcap:
            snowcap(hi, cen, 0.7, rr, part=False, over=1.05)
        elif pointed:
            # snow on the fang's shoulder, sliding off one side
            j0 = rr.randint(0, k - 1)
            arc = [hi[(j0 + j) % k] for j in range(4)]
            hull('snieg', [cen + (p - cen) * 1.05 - Vector((0, 0, 0.25)) for p in arc]
                 + [cen + (apex - cen) * 0.55, cen + (arc[1] - cen) * 0.5 + Vector((0, 0, 0.6))])
        cx, cy, z = nx, ny, z + th
    return Vector((cx, cy, z)), hi


def spire(name, x, y, h, r0, seed, rtop=None, lean=(0.0, 0.0), pointed=False, z0=0.0, caps=0.85, blades=3):
    """A tall rock spire: a main faceted column with 2-4 lower side blades grown onto it (a crag, not a pillar),
    snow on the steps and blade tops, icicles under the lips. Returns the top centre (x, y, z) for a nest."""
    global GROUP
    GROUP = name
    rr = random.Random(seed * 31 + 7)
    rtop = rtop or max(2.6, r0 * 0.38)
    asp = rr.uniform(0.68, 0.85)
    rot = rr.uniform(0, 3.14)
    mats = [('skala', 'skala2', 'skala3')[(seed + j) % 3] for j in range(3)]
    top, _ = column(x, y, z0, h, r0, rtop, rr, mats, asp, rot, lean, pointed, steps=caps * 1.2)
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
    return (top.x, top.y, top.z + (0.7 if not pointed else 0.0))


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
    hull('skala2', pts)
    hull('snieg', [P(u, v, 0.0) for u in (-L / 2 - 0.1, L / 2 + 0.1) for v in (-1.0, D + 0.15)]
         + [P(u, v, 0.45) for u in (-L / 2 + 0.4, L / 2 - 0.4) for v in (-0.6, D - 0.4)])
    if ice:
        for k in range(int(L / 1.1)):
            u = -L / 2 + 0.5 + k * 1.1 + rr.uniform(-0.2, 0.2)
            icicle(P(u, D - 0.1, 0)[:2], z - 0.6, rr.uniform(0.8, 2.4), 0.28)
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
        hull(('skala', 'skala2', 'skala3')[i % 3], blobs[i] + blobs[i + 1])
    d = (b_ - a)
    side = Vector((-d.y, d.x, 0)).normalized()
    for i in range(1, N - 1):
        p0, p1 = cen[i], cen[i + 1]
        rr_ = min(RS[i], RS[i + 1]) * 0.9
        top = [p + Vector((0, 0, rr_ * 0.72)) + side * s * rr_ * 0.65 for p in (p0, p1) for s in (-1, 1)]
        hull('snieg', top + [p + Vector((0, 0, 0.45)) for p in top[:1]] + [(p0 + p1) / 2 + Vector((0, 0, rr_ * 0.72 + 0.5))])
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
    for (x0, y0, _), (x1, y1, _) in zip(RAMP, RAMP[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / (vx * vx + vy * vy)))
        if math.hypot(x - x0 - vx * t, y - y0 - vy * t) < d:
            return True
    return False


def plateau():
    global GROUP
    GROUP = 'plaskowyz'
    rr = random.Random(41)
    N = 22
    pts = []
    tops = []
    for i in range(N):
        t = 2 * math.pi * (i + 0.5) / N
        for zz, a, b in ((-1.0, 28.0, 23.0), (6.0, 26.0, 21.0), (PTOP, PA, PB)):
            q = rr.uniform(0.97, 1.02) if zz < PTOP else 1.0
            px, py = sup(a, b, t)
            pts.append((PCX + px * q, PCY + py * q, zz))
            if zz == PTOP:
                tops.append((PCX + px, PCY + py))
    hull('skala2', pts)
    # the snow top (flat, open; slightly inset bevel)
    hull('snieg', [(x + (x - PCX) * 0.012, y + (y - PCY) * 0.012, PTOP - 0.3) for x, y in tops]
         + [(PCX + (x - PCX) * 0.975, PCY + (y - PCY) * 0.975, PTOP + 0.55) for x, y in tops])
    # cliff buttresses: break up the smooth hull (not where the ramp hugs the cliff)
    for i in range(30):
        t = 2 * math.pi * (i + rr.uniform(-0.3, 0.3)) / 30
        bx, by = sup(27.0, 22.0, t)
        x, y = PCX + bx, PCY + by
        if near_ramp(x, y, 7.5):
            continue
        hgt = rr.uniform(7, 13.2)
        w = rr.uniform(3.0, 5.0)
        out = Vector((bx / 27.0 ** 2 * 4, by / 22.0 ** 2 * 4, 0)).normalized()
        c = Vector((x, y, 0)) - out * 1.5
        side = Vector((-out.y, out.x, 0))
        ps = []
        for s in (-1, 1):
            ps.append(c + side * s * w / 2 + out * rr.uniform(0.6, 1.6) + Vector((0, 0, -1.0)))
            ps.append(c + side * s * w * 0.45 - out * 0.4 + Vector((0, 0, hgt * rr.uniform(0.9, 1.0))))
            ps.append(c + side * s * w * 0.4 - out * 3.0 + Vector((0, 0, hgt)))
            ps.append(c + side * s * w * 0.5 - out * 3.0 + Vector((0, 0, -1.0)))
        ps.append(c + out * rr.uniform(1.4, 2.4) + Vector((0, 0, hgt * 0.45)))
        hull(('skala', 'skala3', 'skala_c')[i % 3], ps)
        if hgt > 9 and rr.random() < 0.7:
            top = c + Vector((0, 0, hgt))
            hull('snieg', [top + side * s * w * 0.42 + out * o + Vector((0, 0, z)) for s in (-1, 1) for o in (0.2, -2.6)
                           for z in (-0.2,)] + [top - out * 1.2 + Vector((0, 0, 0.5))])
    # icicles along the top rim (skip the ramp's arrival)
    for i in range(0, len(tops)):
        x, y = tops[i]
        x2, y2 = tops[(i + 1) % len(tops)]
        for k in range(3):
            t = (k + rr.uniform(0.2, 0.8)) / 3
            px, py = x + (x2 - x) * t, y + (y2 - y) * t
            if near_ramp(px, py, 5) or rr.random() < 0.35:
                continue
            icicle((PCX + (px - PCX) * 1.015, PCY + (py - PCY) * 1.015), PTOP - 0.2, rr.uniform(0.8, 2.6), 0.3)
    # outcrops and drifts along the plateau's back edge (the front and middle stay open for the fight)
    for k, (x, y, s) in enumerate(((-19, 25, 2.6), (-21, 16, 1.8), (19, 27, 2.2), (-12, 30.5, 1.6), (12, 31, 1.7),
                                   (21, 22, 1.4))):
        rock(('skala', 'skala3')[k % 2], (x, y, PTOP + 0.4), (s * 1.4, s, s * 1.1), 600 + k, 11)
        hull('snieg', [(x + s * 1.2 * math.cos(a), y + s * 0.9 * math.sin(a), PTOP + 0.4 + s * 0.55) for a in
                       (0.3, 1.9, 3.4, 4.9)] + [(x, y, PTOP + 0.6 + s * 1.05)])
    for k, (x, y) in enumerate(((-16, 31), (0, 32), (16, 30.5), (-22, 6), (22, 3), (-20, -1))):
        drift((x, y, PTOP + 0.4), 3.2, 2.0, 0.9, 700 + k)
    crystal((-21.0, 9.5, PTOP + 0.4), 3.2, 71)
    crystal((18.5, 25.5, PTOP + 0.4), 2.6, 72)


def ramp():
    global GROUP
    GROUP = 'rampa'
    rr = random.Random(55)
    W = RAMP_W / 2
    for i, ((x0, y0, z0), (x1, y1, z1)) in enumerate(zip(RAMP, RAMP[1:])):
        a, b = Vector((x0, y0, z0)), Vector((x1, y1, z1))
        d = (b - a)
        dh = Vector((d.x, d.y, 0)).normalized()
        side = Vector((-dh.y, dh.x, 0))
        # inward = towards the plateau centre
        mid = (a + b) / 2
        if side.dot(Vector((PCX - mid.x, PCY - mid.y, 0))) < 0:
            side = -side
        e = dh * 0.6
        a2 = a - e - Vector((0, 0, d.z / d.length * 0.6))
        b2 = b + e + Vector((0, 0, d.z / d.length * 0.6))
        # trodden snow path slab
        top = [a2 - side * W, a2 + side * W, b2 + side * W, b2 - side * W]
        hull('sciezka', [p for p in top] + [p - Vector((0, 0, 0.7)) for p in top])
        # rock support down to the ground, merging into the cliff
        if max(z0, z1) > 0.5:
            sup_ = []
            for p in (a, b):
                zt = p.z - 0.6
                if zt < 0.1:
                    zt = 0.1
                sup_ += [p - side * (W + 0.3) + Vector((0, 0, zt - p.z)), p - side * (W + 1.4 + p.z * 0.12) + Vector((0, 0, -1.0 - p.z)),
                         p + side * (W + 4.0) + Vector((0, 0, -1.0 - p.z)), p + side * (W + 3.0) + Vector((0, 0, zt - p.z))]
            hull(('skala', 'skala3')[i % 2], sup_)
            # talus: chunky boulders at the foot of the support
            for k in range(int(d.length / 6)):
                t = (k + 0.5) / int(d.length / 6)
                p = a.lerp(b, t)
                o = W + 2.0 + p.z * 0.12
                s_ = 1.4 + min(p.z, 8) * 0.12
                rock(('skala', 'skala3', 'skala2')[(i + k) % 3], (p.x - side.x * o, p.y - side.y * o, s_ * 0.3),
                     (s_ * 1.5, s_ * 1.1, s_), 900 + i * 10 + k, 10)
        # curb rocks with snow on the outer edge, bone stakes with rags
        steps = int(d.length / 3.2)
        for k in range(steps):
            t = (k + rr.uniform(0.2, 0.8)) / steps
            p = a.lerp(b, t) - side * (W - 0.4)
            if rr.random() < 0.45:
                s = rr.uniform(0.6, 1.0)
                rock(('skala', 'skala3')[k % 2], (p.x, p.y, p.z + 0.2), (s * 1.2, s, s * 0.8), 950 + i * 20 + k, 8)
                hull('snieg', [(p.x + s * math.cos(q), p.y + s * 0.8 * math.sin(q), p.z + 0.2 + s * 0.45) for q in (0.3, 2.2, 4.2)]
                     + [(p.x, p.y, p.z + 0.4 + s * 0.85)])
            elif rr.random() < 0.3 and p.z > 1:
                # a short icicle fringe under the path's outer lip
                for j in range(3):
                    q = p - side * 0.5 + dh * (j - 1) * 0.9
                    icicle((q.x, q.y), p.z - 0.8, rr.uniform(0.7, 1.8), 0.25)
        if i in (0, 2, 4):
            p = a.lerp(b, 0.55) - side * (W - 0.3)
            bone_stake(tuple(p), math.atan2(dh.y, dh.x), 300 + i)
    # landings at the bends (round)
    for (x, y, z) in RAMP[1:-1]:
        hull('sciezka', [(x + (W + 0.2) * math.cos(t), y + (W + 0.2) * math.sin(t), zz)
                         for t in [2 * math.pi * k / 8 for k in range(8)] for zz in (z - 0.04, z - 0.75)])
    # feathers on the path
    for k in range(16):
        i = rr.randint(0, len(RAMP) - 2)
        a, b = Vector(RAMP[i]), Vector(RAMP[i + 1])
        p = a.lerp(b, rr.uniform(0, 1))
        feather((p.x + rr.uniform(-2, 2), p.y + rr.uniform(-2, 2), p.z + 0.03), rr.uniform(0, 6.28), rr.uniform(1.0, 1.8),
                rr.choice(('pioro', 'pioro2', 'pioro3')), pitch=-0.04)


def bone_stake(c, yaw, seed):
    """A tall bone/branch stake on the path edge with rag strips and a feather bunch (harpy territory marker)."""
    rr = random.Random(seed)
    x, y, z = c
    h = rr.uniform(4.0, 5.2)
    pole('galaz3', (x, y, z - 0.5), (x + 0.2, y, z + h), 0.2, 4, 0.12)
    bone((x - 0.9, y, z + h - 0.9), (x + 1.1, y + 0.1, z + h - 0.6), 0.14)
    for k in range(3):
        rag((x - 0.6 + k * 0.6, y, z + h - 0.9), yaw, 0.45, rr.uniform(1.4, 2.2),
            ('szmata_r', 'szmata_b', 'szmata_n')[(seed + k) % 3], seed * 7 + k, tilt=0.05)
    for k in range(4):
        feather((x + 0.2, y, z + h - 0.1), rr.uniform(0, 6.28), rr.uniform(1.0, 1.4), ('pioro', 'pioro2')[k % 2],
                pitch=-rr.uniform(0.9, 1.3), roll=1.57)


# ---------------------------------------------------------------- the frozen waterfall and the pool
def waterfall():
    global GROUP
    GROUP = 'wodospad'
    rr = random.Random(77)
    # the lip ledge on the cliff spire S4 (east face)
    top = 24.5
    hull('skala3', [(-49.5, y, z) for y in (-5.0, 8.0) for z in (top - 2.5, top)] +
         [(-43.5, y, z) for y in (-4.2, 7.2) for z in (top - 1.6, top)] + [(-47, 1.5, top - 5.0)])
    hull('snieg', [(-49.5, y, top - 0.1) for y in (-5.2, 8.2)] + [(-43.2, y, top - 0.1) for y in (-4.4, 7.4)]
         + [(-48.0, y, top + 0.7) for y in (-4.0, 7.0)])
    # frozen cascade: bulging ice columns from the lip down to the pool
    for k in range(9):
        y = -3.6 + k * 1.3 + rr.uniform(-0.3, 0.3)
        r = rr.uniform(0.8, 1.5) * (1.15 if 2 < k < 7 else 0.85)
        path = [(-44.6, y, top + 0.2), (-43.2 + rr.uniform(-0.3, 0.3), y, top - 6),
                (-42.4 + rr.uniform(-0.4, 0.4), y + rr.uniform(-0.3, 0.3), top - 13),
                (-41.4 + rr.uniform(-0.5, 0.5), y, 5.0), (-39.8, y + rr.uniform(-0.5, 0.5), -0.2)]
        rad = [r * 0.7, r, r * 1.15, r * 1.25, r * 1.6]
        for j in range(len(path) - 1):
            p0, p1 = Vector(path[j]), Vector(path[j + 1])
            ring = []
            for p, rq in ((p0, rad[j]), (p1, rad[j + 1])):
                for q in range(6):
                    t = 2 * math.pi * (q + 0.5 * (j % 2)) / 6
                    ring.append((p.x + rq * 0.75 * math.cos(t), p.y + rq * math.sin(t), p.z))
            hull('lod' if (k + j) % 3 else 'lod2', ring)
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
    ribcage((30.0, -34.0, 0.0), 0.5, 9.0, 91, 1.15)
    bone_pile((-12.0, -38.0, 0.0), 6, 92)
    bone_pile((14.0, -27.0, 0.0), 4, 93, 1.2)
    bone_pile((-6.0, 24.0, PTOP + 0.5), 5, 94, 1.4)
    bone_pile((10.0, 10.0, PTOP + 0.5), 3, 95, 1.0)
    bone_pile((42.0, -12.0, 0.0), 4, 96, 1.2)
    GROUP = 'piora'
    rr = random.Random(97)
    # feathers scattered over the base and the plateau (they fall when the harpies dive)
    for k in range(60):
        if k < 38:
            x, y, z = rr.uniform(-44, 44), rr.uniform(-54, -20), 0.03
        else:
            x, y, z = rr.uniform(-19, 19), rr.uniform(-1, 30), PTOP + 0.58
        if near_ramp(x, y, 4.0):
            continue
        feather((x, y, z), rr.uniform(0, 6.28), rr.uniform(1.0, 2.2), rr.choice(('pioro', 'pioro', 'pioro2', 'pioro3')),
                pitch=-0.03, roll=rr.uniform(-0.05, 0.05))
    GROUP = 'rekwizyty'
    # boulders with snow round the edge of the base (the middle stays open)
    for k, (x, y, s) in enumerate(((-28, -50, 2.4), (-18, -56, 1.6), (12, -57, 2.0), (30, -52, 1.5), (40, -24, 2.6),
                                   (-46, -22, 2.2), (-52, -30, 1.6), (56, -26, 2.0), (22, -20, 1.2), (-4, -58, 1.3),
                                   (-24, -23, 1.1))):
        rock(('skala', 'skala2', 'skala3')[k % 3], (x, y, s * 0.35), (s * 1.4, s * 1.1, s), 1000 + k, 12)
        hull('snieg', [(x + s * 1.15 * math.cos(a), y + s * 0.9 * math.sin(a), s * 0.35 + s * 0.45) for a in
                       (0.2, 1.5, 2.8, 4.1, 5.3)] + [(x, y, s * 0.35 + s * 1.0)])
    for k, (x, y) in enumerate(((-36, -40), (-8, -48), (20, -45), (46, -36), (38, -6), (-24, -30))):
        drift((x, y, 0.0), rr.uniform(3, 5), rr.uniform(2, 3), rr.uniform(0.7, 1.1), 1100 + k)
    # hunters' leftovers at the ramp foot: a lantern post (the only warm light), a warning totem, a broken spear, a
    # round shield in the snow
    lx, ly = -42.0, -22.0
    pole('drewno', (lx, ly, -0.5), (lx, ly, 6.2), 0.22, 5)
    pole('drewno', (lx, ly, 5.8), (lx + 1.6, ly, 6.0), 0.12, 4)
    hull('metal', [(lx + 1.6 + dx, ly + dy, 4.3 + dz) for dx in (-0.45, 0.45) for dy in (-0.45, 0.45) for dz in (0, 1.2)]
         + [(lx + 1.6, ly, 5.9)])
    box('okno', (lx + 1.6, ly, 4.9), (0.72, 0.72, 0.8))
    LIGHTS.append(((lx + 1.6, ly - 1.0, 4.9), 260, (1.0, 0.62, 0.3)))
    tx, ty = -30.0, -23.0
    pole('galaz3', (tx, ty, -0.5), (tx + 0.3, ty, 7.0), 0.26, 5, 0.16)
    pole('galaz3', (tx - 1.4, ty, 5.4), (tx + 1.6, ty, 5.7), 0.14, 4)
    skull((tx + 0.3, ty - 0.2, 7.0), 0.15, 1.1)
    for k in range(4):
        rag((tx - 1.1 + k * 0.75, ty, 5.5), 0.0, 0.5, 1.8 + 0.3 * (k % 2), ('szmata_r', 'szmata_b', 'szmata_n', 'szmata_r')[k],
            1200 + k, tilt=0.05)
    for k in range(5):
        feather((tx + 0.2, ty, 6.5), k * 1.25, 1.5, ('pioro', 'pioro2')[k % 2], pitch=-1.0, roll=1.57)
    pole('drewno', (-34.0, -28.0, 0.1), (-31.0, -26.8, 0.55), 0.09, 4)
    pole('drewno', (-30.6, -27.6, 0.3), (-29.0, -29.5, 1.4), 0.09, 4)
    hull('metal', [(-29.0, -29.5, 1.4), (-28.6, -30.0, 2.3), (-29.25, -29.9, 1.5), (-28.75, -29.1, 1.5)])
    cyl('drewno', (-36.5, -30.0, 0.35), 1.2, 0.18, 8, rot=(0.35, 0.1, 0))
    cyl('metal', (-36.5, -30.08, 0.5), 0.35, 0.18, 6, rot=(0.35, 0.1, 0))
    # loose gold dropped by a harpy on the base
    coins((4.0, -34.0, 0.0), 0.7, 1300, 5)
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
    spire('iglica_4', -55.0, 2.0, 30.0, 11.5, 4, rtop=3.2, pointed=True, lean=(1.0, 0.0))  # the waterfall cliff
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
    nest('gniazdo_matki', (-6.0, 23.0, PTOP + 0.45), 8.0, 101, eggs=3, loot=3, bones=4, rags=4, layers=4, under=0.2,
         banner=True)
    nest('gniazdo_iglica_1', t1, 5.6, 102, eggs=2, loot=2, bones=3, rags=2)
    nest('gniazdo_iglica_2', t2, 5.0, 103, eggs=1, loot=2, bones=2, rags=2)
    nest('gniazdo_iglica_3', t3, 5.2, 104, eggs=2, loot=1, bones=3, rags=3)
    nest('gniazdo_iglica_5', t5, 4.6, 105, eggs=0, loot=2, bones=2, rags=2)
    nest('gniazdo_iglica_6', t6, 4.2, 106, eggs=1, loot=1, bones=2, rags=2)
    nest('gniazdo_iglica_8', t8, 4.0, 107, eggs=1, loot=1, bones=2, rags=1)
    nest('gniazdo_luk', tuple(ta), 3.6, 108, eggs=0, loot=1, bones=1, rags=2, layers=2)
    nest('gniazdo_polka_1', l1, 3.0, 109, eggs=1, loot=0, bones=1, rags=1, layers=2, under=0.4)
    nest('gniazdo_polka_5', l5, 3.0, 110, eggs=0, loot=1, bones=1, rags=1, layers=2, under=0.4)
    nest('gniazdo_dol', (-24.0, -40.0, 0.0), 5.4, 111, eggs=2, loot=2, bones=3, rags=3, under=0.2)
    nest('gniazdo_plaskowyz', (17.0, 15.0, PTOP + 0.45), 4.2, 112, eggs=0, loot=2, bones=2, rags=2, under=0.2)
    base_props()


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
        hull(m, [C + R @ Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z_0, z_1)])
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
    pts = [(-2, -420), (-6, -160), (-14, -90), (-24, -55), (-34, -30), (-38, -20)]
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
    figure(-34.0, -21.5, 0.0, 0.3)
    figure(1.5, 7.0, PTOP + 0.55, 0.3)
    figure(-3.0, -36.0, 0.0, -0.2)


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
    sc.view_settings.exposure = float(arg('--exp', '0.0'))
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
        ((-20.0, -118.0, 24.0), (4.0, 8.0, 15.0), 24, 'PERSP'),          # (1) approach along the road
        ((96.0, -100.0, 82.0), (0.0, 2.0, 10.0), 28, 'PERSP'),            # (2) 3/4 game camera from above
        ((3.0, -9.0, PTOP + 7.0), (-8.0, 26.0, PTOP + 10.0), 21, 'PERSP'),  # (3) player eye on the plateau
        ((0.0, 2.0, 300.0), (0.0, 2.0, 0.0), 150.0, 'ORTHO'),             # (4) top-down plan for the montage
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        if kind == 'ORTHO':
            cam.data.type = 'ORTHO'
            cam.data.ortho_scale = lens
            cam.rotation_euler = (0, 0, 0)
            sc.render.resolution_x, sc.render.resolution_y = 800, 800
        else:
            cam.data.type = 'PERSP'
            cam.data.lens = lens
            look_at(cam, tgt)
            sc.render.resolution_x, sc.render.resolution_y = 1280, 800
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
