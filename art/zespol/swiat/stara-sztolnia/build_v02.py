"""Stara Sztolnia v02 (swiat.stara-sztolnia): the winch hall of the Old Adit (lvl 45 shortcut, Whispering Meadows ->
Burnt Wastes), an interior set for the ENLARGED hall of Data/Terrain/Tunnels `stara_sztolnia` (WPISY.md: r 24 -> 42,
h 24 -> 42; the same middle, floor, passages and walking line). v01 (build.py) was for the hall of r 24.

The hall: a round room, middle world (2478, -1010), floor y 13, radius 42, 42 studs floor to roof. The passage (20 wide,
18 high) comes in from the Meadows at Blender (-5.0, -41.7) and goes out to the Ashen side at (-2.8, 41.9). The walking
line (9 studs each side) carries only flat rails; the fighting floor (middle (4, -1), radius 16) is empty.

West: a timber winding wheel 50 studs across, its lower half in a railed shaft 20 x 58 with the Ashen heat at its
bottom; at the shaft's north end a roofed lift tower with the cage stuck half-way. Three levels of track: the incline
climbs from the floor by the Meadows portal round the east wall and over the Ashen portal to the high platform at 28
(walkable all the way); the wall gallery and the long bridge at 22, broken over the way, the ore train hanging off its
end; the crusher's siding at 11. North-east: the crystal wall, floor to roof, blue with copper. South-west: the
cave-in, a thin shaft of daylight on the row of helmets and the tally slab. The south is damp, the north dry and hot.

Units: 1 Blender unit = 1 stud. Origin = middle of the hall on its floor. Blender Z up, the GLB is Y up; +Y is the
way on to the Ashen side (rot 180 in Data/WorldModels). One object per element group (sztolnia_<group>), the marker
cube `world_old_adit_01__ref` at the origin. The shaft goes 22 studs under the floor (carved in the rock, WPISY.md).
The rock shell, passages and people in the renders are not in the GLB.

    /tmp/bpyenv/bin/python build_v02.py [--no-render] [--samples 24] [--shots 1234] [--res 1.0]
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
OUT = arg('--out', HERE)
SAMPLES = int(arg('--samples', '24'))
RES = float(arg('--res', '1.0'))
RENDER = '--no-render' not in argv
REF = 'world_old_adit_01'

PAL = {
    # timber: old dark sets, planks, fresh pale patches, splintered wood
    'belki': '#4E3727', 'drewno': '#6E4A2E', 'deski': '#8A6240', 'stare': '#75604A', 'lata': '#A98052',
    'drzazga': '#C09A68',
    # iron, copper, rust, chains
    'metal': '#33343A', 'rdza': '#74452F', 'szyna': '#5C5E66', 'lancuch': '#43444C', 'lina': '#86704E',
    # rock: cool slate, warm Ashen rock, millstone
    'skala': '#565C68', 'skala2': '#474C58', 'skala_c': '#6A4C40', 'skala_c2': '#553B33', 'szyb': '#2C2A30',
    'kamien': '#8E8C88', 'kamien2': '#74726F', 'czern': '#0C0B0E',
    # ore and crystal
    'miedz': '#D27A3E', 'miedz2': '#4E9C84', 'krysztal': '#1F78E8', 'krysztal2': '#1E44A8', 'krysztal_m': '#D8662A', 'ruda': '#4A4240',
    # light
    'ogien': '#FFB35C', 'okno': '#F4B862', 'zar': '#FF6A1E', 'zar2': '#B43C12', 'swit': '#BFD6F2',
    # damp side
    'mech': '#55803E', 'mech2': '#416A34', 'paproc': '#5F9A48', 'paproc2': '#477C3C', 'korzen': '#5A4636',
    'woda': '#1E3440', 'potok': '#4F8494', 'grzyb': '#C8D8C0',
    # signs, helmets, hut
    'kreda': '#D8D4C8', 'znak': '#B8482E', 'helm': '#8C7A5A', 'helm2': '#6C7078', 'skora': '#5E4230',
    'dach': '#4B3A35', 'dach2': '#3A2D29', 'worek': '#A8966E', 'beczka': '#6E5A44', 'obrecz': '#3A3634', 'popiol': '#7C7470',
}
EMIT = {'ogien': 5.0, 'okno': 1.4, 'zar': 8.0, 'zar2': 3.0, 'krysztal': 0.55, 'krysztal2': 0.4, 'krysztal_m': 0.4, 'swit': 3.0}
ROUGH = {'woda': 0.06, 'metal': 0.5, 'szyna': 0.35, 'miedz': 0.3, 'krysztal': 0.15, 'krysztal2': 0.15, 'krysztal_m': 0.2, 'potok': 0.15,
         'lancuch': 0.45, 'helm2': 0.4}
METAL = {'metal': 0.5, 'szyna': 0.7, 'miedz': 0.7, 'lancuch': 0.6, 'helm2': 0.5}
CTX = {'c_skala': '#4A505C', 'c_skala2': '#414754', 'c_skala3': '#545A66', 'c_ciep': '#5A463F', 'c_ciep2': '#4C3A35',
       'c_ziemia': '#5C5044', 'c_ziemia2': '#4E4840', 'c_ziemia3': '#66503F', 'c_drewno': '#4E3727',
       'c_szyna': '#5C5E66', 'c_ogien': '#FFB35C', 'c_man': '#3C4560', 'c_man2': '#B08A68'}
EMIT.update({'c_ogien': 5.0})
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261223)
LIGHTS = []
HR, HH = 42.0, 42.0             # the hall's radius and height (the enlarged hall, WPISY.md)
DS, DN = -96.8, 93.8            # where the passage meets the hall (degrees, Meadows and Ashen side)
WX, WZ, WR = -27.0, 8.0, 25.0   # the wheel: plane x = WX, axle height, radius
SHAFT = [(-37, -17), (-31, -28), (-20, -28), (-16.5, -22), (-16.5, 30), (-26, 30), (-31, 27), (-37, 17)]
SHAFT_Z = -22.0
CHIM = (-21.5, -33.0)           # the cave-in's chimney in the roof
HOT, BLUE, COPPER, DAY = (1.0, 0.36, 0.1), (0.3, 0.55, 1.0), (1.0, 0.5, 0.25), (0.62, 0.78, 1.0)
WARM = (1.0, 0.66, 0.34)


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


def poly(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: BMg.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        BMg.faces.new([mp[v] for v in f.verts])
    b.free()



# ---------------------------------------------------------------- helpers of this set
def lerp(a, b, t):
    return a + (b - a) * t


def pol(deg, r, z=0.0):
    a = math.radians(deg)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def face_in(deg):
    """rz that turns local -Y to the hall's middle for a thing standing at angle deg."""
    return math.radians(deg - 90)


def facing(m, pts, toward):
    """One polygon turned so that its front looks at `toward`."""
    p = [Vector(q) for q in pts]
    n = (p[1] - p[0]).cross(p[2] - p[0])
    c = sum(p, Vector()) / len(p)
    poly(m, p if n.dot(Vector(toward) - c) > 0 else list(reversed(p)))


def lamp(c, s=1.0, power=230, light=True):
    """Mine lantern: iron cage, warm glass; sits on a shelf or a post's face."""
    x, y, z = c
    cyl('metal', (x, y, z + 0.75 * s), 0.62 * s, 0.45 * s, 4, 0.14 * s, (0, 0, math.pi / 4))
    cyl('ogien', (x, y, z - 0.6 * s), 0.42 * s, 1.35 * s, 6)
    cyl('metal', (x, y, z - 0.85 * s), 0.62 * s, 0.25 * s, 4)
    for k in range(3 if s > 1.15 else 0):
        a = k * 2.094 + 0.5
        box('metal', (x + 0.5 * s * math.cos(a), y + 0.5 * s * math.sin(a), z), (0.1 * s, 0.1 * s, 1.5 * s))
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z))), power, WARM))


def chain(a, b_, w=0.95, step=1.25, m='lancuch', n=None):
    a, b_ = Vector(a), Vector(b_)
    L = (b_ - a).length
    n = n or max(1, int(L / step))
    q = (b_ - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for i in range(n):
        c = a.lerp(b_, (i + 0.5) / n)
        h = L / n * 0.62
        rw, rt = (w, w * 0.34) if i % 2 else (w * 0.34, w)
        hull(m, [(sx * rw / 2, sy * rt / 2, sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)],
             Matrix.Translation(c) @ q)


def crystal(c, d, L, r, m='krysztal'):
    """Six-sided (here five) shard from c along d."""
    d = Vector(d).normalized()
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    pts = [(rr * math.cos(1.2566 * i), rr * math.sin(1.2566 * i), z) for i in range(5)
           for rr, z in ((r * 0.75, 0), (r, L * 0.62))] + [(0, 0, L)]
    hull(m, pts, Matrix.Translation(Vector(c)) @ q)


def cluster(c, d, n, s, seed):
    rr = random.Random(seed)
    d = Vector(d).normalized()
    for k in range(n):
        v = d + Vector((rr.uniform(-0.75, 0.75), rr.uniform(-0.75, 0.75), rr.uniform(-0.55, 0.75)))
        p = Vector(c) + Vector((rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5))) * s
        crystal(p, v, s * rr.uniform(1.0, 2.3), s * rr.uniform(0.2, 0.36), 'krysztal' if k % 3 else 'krysztal2')


def splinter(c, d, r, L, seed, m='drzazga', n=4):
    """A torn timber end: a few pale spikes along d."""
    rr = random.Random(seed)
    d = Vector(d).normalized()
    side = d.orthogonal().normalized()
    up = d.cross(side)
    for k in range(n):
        o = side * rr.uniform(-r, r) + up * rr.uniform(-r, r)
        limb(m, Vector(c) + o - d * 0.3, Vector(c) + o * 1.1 + d * L * rr.uniform(0.5, 1.0), r * 0.42, 0.0, 4)


def cart(c, rot, load=True, seed=0, wheels=4, m='rdza'):
    """Ore cart, 3.4 wide, 5.6 long (along local x), 3.9 high on its wheels."""
    rr = random.Random(seed)
    with place(c, rz=rot[2], rx=rot[0], ry=rot[1]):
        hull(m, [(sx * (2.2 if z < 2 else 2.75), sy * (1.2 if z < 2 else 1.7), z) for sx in (-1, 1) for sy in (-1, 1)
                 for z in (1.25, 3.7)])
        for sy in (-1, 1):
            box('metal', (0, sy * 1.68, 3.75), (5.8, 0.28, 0.35))
            beam('metal', (0, sy * 1.3, 1.3), (0, sy * 1.78, 3.7), 0.18, 0.5)
        for sx in (-1, 1):
            box('metal', (sx * 2.76, 0, 3.75), (0.28, 3.5, 0.35))
            box('metal', (sx * 2.9, 0, 1.35), (0.7, 0.7, 0.5))
        box('belki', (0, 0, 1.05), (5.0, 2.0, 0.4))
        k = 0
        for sx in (-1, 1):
            for sy in (-1, 1):
                if k < wheels:
                    cyl('metal', (sx * 1.4, sy * 1.55 + 0.15, 0.75), 0.75, 0.3, 7, None, (math.pi / 2, 0, 0))
                k += 1
        if load:
            for k in range(3):
                rock('miedz' if k == 1 else ('miedz2' if k == 3 else 'ruda'),
                     (rr.uniform(-1.6, 1.6), rr.uniform(-0.8, 0.8), 3.9), (1.1, 0.9, 0.8), seed * 7 + k, 8)
            cluster((rr.uniform(-1, 1), 0, 4.2), (0, 0, 1), 2, 0.6, seed)


def ore_heap(c, r, h, seed, n=9):
    rr = random.Random(seed)
    cyl('ruda', (c[0], c[1], c[2] - 0.1), r, h * 0.7, 9, r * 0.3)
    for k in range(n):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.2, 1.1) * r
        z = c[2] + max(0.15, h * 0.7 * (1 - d / r))
        rock(('ruda', 'skala2', 'miedz', 'ruda', 'miedz2')[k % 5], (c[0] + d * math.cos(a), c[1] + d * math.sin(a), z),
             (0.65, 0.55, 0.5), seed * 11 + k, 7)
    cluster((c[0], c[1], c[2] + h * 0.6), (0, 0, 1), 3, 0.55, seed)


def rails(pts, gauge, z=0.2, sleepers=0.0, w=0.3, sm='belki'):
    """Two rails along a polyline (x, y, z) with sleepers every `sleepers` studs."""
    P = [Vector(p) for p in pts]
    for sd in (-1, 1):
        sweep('szyna', P, sd * gauge / 2, z, w, 0.35)
    if sleepers:
        for i in range(len(P) - 1):
            d = P[i + 1] - P[i]
            n = max(1, round(d.length / sleepers))
            for k in range(n):
                c = P[i].lerp(P[i + 1], (k + 0.5) / n)
                box(sm, (c.x, c.y, c.z + 0.06), (0.9, gauge + 1.5, 0.22), (0, 0, math.atan2(d.y, d.x) + R.uniform(-0.05, 0.05)))


# ---------------------------------------------------------------- the shaft, the lift tower, the wheel
def shaft():
    global G
    G = 'szyb'
    n = len(SHAFT)
    levels = [(0.0, 'szyb'), (-4.0, 'skala2'), (-11.0, 'skala_c2'), (-17.5, 'zar2'), (SHAFT_Z, None)]
    for i in range(n):
        a, b_ = Vector((*SHAFT[i], 0)), Vector((*SHAFT[(i + 1) % n], 0))
        t = (b_ - a).normalized()
        inward = Vector((-t.y, t.x, 0))          # the outline runs counter-clockwise
        L = (b_ - a).length
        for (z0, m), (z1, _) in zip(levels, levels[1:]):
            facing(m, [a + Vector((0, 0, z0)), b_ + Vector((0, 0, z0)), b_ + Vector((0, 0, z1)), a + Vector((0, 0, z1))],
                   (a + b_) / 2 + inward * 5 + Vector((0, 0, z0)))
        for k in range(2):                       # timber cribbing round the shaft's mouth
            if (i * 3 + k) % 7 == 5:
                continue
            c = (a + b_) / 2 + inward * 0.35 + Vector((0, 0, -0.6 - k * 1.35))
            box('belki' if (i + k) % 2 else 'drewno', c, (L, 0.9, 1.15), (0, 0, math.atan2(t.y, t.x)))
        rr = random.Random(i + 40)
        for k in range(int(L / 11) + 1):          # raw rock and the glow climbing its cracks
            c = a.lerp(b_, rr.uniform(0.1, 0.9)) + Vector((0, 0, rr.uniform(-18, -6)))
            rock('skala_c2' if c.z < -10 else 'skala2', c, (2.0, 2.0, 2.4), 60 + i * 9 + k, 8)
        for k in range(int(L / 9) + 1):
            p = a.lerp(b_, (k + rr.uniform(0.3, 0.7)) / (int(L / 9) + 1)) + inward * 0.25 + Vector((0, 0, -18))
            for j in range(3):
                q = p + t * rr.uniform(-1.6, 1.6) + Vector((0, 0, rr.uniform(3.0, 4.4)))
                beam('zar', p, q, 0.24, 0.6 - 0.16 * j)
                p = q
    cx, cy = -26.5, 0.0
    poly('zar2', [(x, y, SHAFT_Z) for x, y in SHAFT])
    rr = random.Random(7)
    for k in range(11):
        y = -24 + k * 5
        beam('zar', (-34.5, y + rr.uniform(-2, 2), SHAFT_Z + 0.25), (-18, y + rr.uniform(-2, 2), SHAFT_Z + 0.25), 0.3, 1.1)
    for k in range(11):
        rock('szyb', (rr.uniform(-34, -19), -25 + k * 5.0, SHAFT_Z + 0.2), (2.6, 2.0, 1.0), 90 + k, 8)
    for z, e in ((-14, 2100), (-3.0, 1150)):
        for y in (-17, 0, 17):
            LIGHTS.append(((-21.0 if z > -10 else -26.5, y, z), e, HOT))
    # kerb and railing on the hall's side: posts, two rails; a bay torn away, gaps for the bearing and the lift
    x = -16.0
    for y0, y1 in ((-22, -4.4), (4.4, 21.2)):
        beam('drewno', (x, y0, 0.35), (x, y1, 0.35), 0.8, 0.9)
    beam('drewno', (-16.0, -22, 0.35), (-19.7, -28.3, 0.35), 0.8, 0.9)
    posts = [(-19.5, -28.2), (-17.7, -25.1), (-16, -22), (-16, -18.2), (-16, -14.4), (-16, -10.6), (-16, -6.8),
             (-16, 6.8), (-16, 10.4), (-16, 14.0), (-16, 17.6), (-16, 20.8)]
    for i, (px, py) in enumerate(posts):
        h = 3.9 if i != 8 else 1.9
        box('belki', (px, py, h / 2), (0.7, 0.7, h), (0, 0, 0.1 * i))
        if i == 8:
            splinter((px, py, h), (0.1, 0, 1), 0.25, 1.3, 31)
    for i in range(len(posts) - 1):
        if i in (6, 7, 8):
            continue
        for z, w in ((3.6, 0.6), (2.1, 0.5)):
            a, b_ = posts[i], posts[i + 1]
            beam('deski' if i % 3 else 'lata', (a[0] + 0.1, a[1], z), (b_[0] + 0.1, b_[1], z + 0.08), 0.3, w)
    beam('deski', (-15.8, 7.0, 3.5), (-15.2, 10.2, 0.4), 0.3, 0.6)
    for i in (2, 6, 10):
        px, py = posts[i]
        lamp((px, py, 4.75), 0.9, 210)


TX, TY, TW, TD = -20.0, 25.0, 2.9, 3.5       # the lift tower: middle, half-width, half-depth


def lift():
    """A roofed four-post lift tower at the shaft's north end, from the glow up through the high platform. The cage
    stuck half-way, tilted, a lantern still alight in it."""
    global G
    G = 'winda'
    top = 35.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('drewno' if sx * sy > 0 else 'belki', (TX + sx * TW, TY + sy * TD, (top - 14) / 2), (0.95, 0.95, top + 14))
    tiers = (0.4, 9.4, 18.4, 27.2, 35.2)
    for k, z in enumerate(tiers):
        for sy in (-1, 1):
            box('belki', (TX, TY + sy * TD, z), (2 * TW - 0.9, 0.7, 0.8))
        for sx in (-1, 1):
            box('belki', (TX + sx * TW, TY, z), (0.7, 2 * TD - 0.9, 0.8))
    for k in range(3):                             # one plain brace a side and tier
        z0, z1 = tiers[k] + 0.5, tiers[k + 1] - 0.5
        s = 1 if k % 2 else -1
        beam('stare', (TX + TW, TY - s * (TD - 0.4), z0), (TX + TW, TY + s * (TD - 0.4), z1), 0.3, 0.6)
        beam('stare', (TX + s * (TW - 0.4), TY + TD, z0), (TX - s * (TW - 0.4), TY + TD, z1), 0.3, 0.6)
    # the roof and the two sheaves under it
    for sy in (-1, 1):
        for k in range(3):
            t = (k + 0.5) / 3
            box('dach' if k % 2 else 'dach2', (TX, TY + sy * (TD + 1.3) * (1 - t), top + 0.4 + 2.7 * t), (2 * TW + 2.6, 2.1, 0.35),
                (-sy * 0.52, 0, 0))
    box('belki', (TX, TY, top + 3.2), (2 * TW + 2.9, 0.6, 0.45))
    for dx in (-1.1, 1.1):
        cyl('metal', (TX + dx - 0.22, TY, 33.4), 1.9, 0.44, 12, None, (0, math.pi / 2, 0))
        cyl('lancuch', (TX + dx - 0.3, TY, 33.4), 0.7, 0.6, 8, None, (0, math.pi / 2, 0))
    cyl('metal', (TX - TW, TY, 33.4), 0.32, 2 * TW, 6, None, (0, math.pi / 2, 0))
    for sx in (-1, 1):
        box('belki', (TX + sx * 2.3, TY, 33.2), (0.6, 2 * TD, 0.8))
    # the cage: planked floor and roof, corner posts, a lattice of plain slats, tilted
    cz = 13.2
    with place((TX, TY, cz), rx=0.12, ry=-0.09):
        w, d, h = 1.95, 2.5, 5.6
        for z, m in ((0, 'deski'), (h, 'dach')):
            box(m, (0, 0, z), (2 * w + 0.5, 2 * d + 0.5, 0.4))
            for sx in (-1, 1):
                box('metal', (sx * (w + 0.2), 0, z), (0.25, 2 * d + 0.7, 0.65))
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('metal', (sx * w, sy * d, h / 2), (0.35, 0.35, h))
        for sx in (-1, 1):
            for z in (1.1, 2.2):
                box('stare', (sx * w, 0, z), (0.2, 2 * d, 0.6))
        for z in (1.1, 2.2):
            box('stare', (0, d, z), (2 * w, 0.2, 0.6))
        crate((-0.6, 1.2, 1.15), 1.9, 0.2)
        lamp((0.7, -0.6, 4.4), 0.9, 330)
    for sx in (-1, 1):
        for sy in (-0.9, 0.9):
            chain((TX + sx * 1.1, TY + sy * 1.9, 33.4), (TX + sx * 1.3, TY + sy * 1.5, cz + 5.8), 0.5, 2.4)
    # the hauling chains from the drum on the wheel's axle up to the sheaves
    for dx in (-0.9, 0.9):
        chain((TX + 1.0 + dx, 0.6, WZ + 2.3), (TX + 1.1 * (1 if dx > 0 else -1), TY - 1.7, 34.1), 0.62, 2.3)


def ring_x(m, x, y, z, dx, r0, r1, w, n):
    """A closed ring in the plane x, r0 to r1, w thick."""
    b = bmesh.new()
    R_ = []
    for i in range(n):
        a = 2 * math.pi * i / n + 0.11
        R_.append([b.verts.new((x + dx + sw * w / 2, y + r * math.cos(a), z + r * math.sin(a))) for r, sw in ((r0, -1), (r1, -1), (r1, 1), (r0, 1))])
    for i in range(n):
        q, r = R_[i], R_[(i + 1) % n]
        for k in range(4):
            b.faces.new((q[k], q[(k + 1) % 4], r[(k + 1) % 4], r[k]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def big_wheel():
    global G
    G = 'kolo'
    rr = random.Random(3)
    turn = 0.11

    def rp(a, r, x):
        return (WX + x, r * math.cos(a), WZ + r * math.sin(a))

    n, wd, off = 32, 2.9, 1.9
    for sx in (-1, 1):
        for i in range(n):
            a0, a1 = turn + 2 * math.pi * i / n, turn + 2 * math.pi * (i + 1) / n - 0.008
            j = rr.uniform(-0.16, 0.16)
            hull('drewno' if (i + sx) % 3 else 'deski',
                 [rp(a, r / math.cos(math.pi / n), sx * off + dx) for a in (a0, a1) for r in (WR - wd + j, WR - 0.4)
                  for dx in (-0.55, 0.55)])
        for i in range(0, n if sx > 0 else 0, 2):       # iron straps over the joints
            a = turn + 2 * math.pi * i / n
            hull('metal', [rp(a + da, r, sx * (off + 0.6) + dx) for da in (-0.035, 0.035) for r in (WR - wd + 0.1, WR - 0.5)
                           for dx in (-0.12, 0.12)])
        ring_x('belki', WX, 0, WZ, sx * (off - 0.05), 11.6, 13.0, 0.8, 16)
        ns = 14
        for i in range(ns):
            a = turn + 2 * math.pi * (i + 0.5) / ns
            if i == 3 and sx > 0:      # one spoke snapped, its stumps torn
                v = Vector(rp(a, 6, 0)) - Vector(rp(a, 5, 0))
                beam('drewno', rp(a, 2.4, sx * off), rp(a, 9.4, sx * off), 1.15, 1.15)
                splinter(rp(a, 9.4, sx * off), v, 0.45, 2.4, 8)
                beam('drewno', rp(a - 0.03, 15.2, sx * off), rp(a, WR - wd + 0.2, sx * off), 1.15, 1.15)
                splinter(rp(a - 0.03, 15.2, sx * off), -v, 0.45, 2.0, 9)
                continue
            beam('drewno' if i % 2 else 'deski', rp(a, 2.4, sx * off), rp(a, WR - wd + 0.2, sx * off), 1.15, 1.15)
        a = turn + 1.18 if sx > 0 else 2.5   # a pale patch bolted over a cracked felloe
        hull('lata', [rp(a + da, r, sx * (off + 0.62) + dx) for da in (-0.13, 0.13) for r in (WR - wd + 0.3, WR - 0.7) for dx in (-0.18, 0.18)])
    for i in range(n):                 # the staves between the two rims
        if i in (4, 5, 13, 21, 22):
            continue
        a = turn + 2 * math.pi * (i + 0.5) / n
        box('deski' if i % 4 else 'stare', rp(a, WR - 1.4, 0), (2.8, 4.0, 0.4), (a - math.pi / 2, 0, 0))
    # hub, axle, iron
    cyl('belki', (WX - 3.0, 0, WZ), 3.3, 6.0, 12, None, (0, math.pi / 2, 0))
    for dx in (-3.1, 2.7):
        cyl('metal', (WX + dx, 0, WZ), 3.6, 0.45, 12, None, (0, math.pi / 2, 0))
    cyl('drewno', (-39.6, 0, WZ), 1.2, 25.4, 8, None, (0, math.pi / 2, 0))
    rock('skala', (-40.2, 0, 3.0), (2.4, 4.6, 5.0), 21, 12)
    box('belki', (-38.4, 0, WZ - 1.8), (1.4, 5.4, 1.5))
    # the drum of the lift, and the bearing: a squat A-trestle on the shaft's edge
    cyl('drewno', (-21.6, 0, WZ), 2.0, 3.9, 10, None, (0, math.pi / 2, 0))
    for dx in (-22.0, -17.8):
        cyl('metal', (dx, 0, WZ), 2.6, 0.4, 12, None, (0, math.pi / 2, 0))
    for k in range(4):
        cyl('lancuch', (-21.2 + k * 0.82, 0, WZ), 2.25, 0.4, 8, None, (0, math.pi / 2, 0))
    bx = -15.2
    for sy in (-1, 1):
        beam('drewno', (bx, sy * 4.6, 0), (bx, sy * 0.9, WZ + 0.6), 1.25, 1.1)
        box('metal', (bx, sy * 4.3, 0.4), (1.3, 1.7, 0.7))
    beam('belki', (bx, -3.4, 2.5), (bx, 3.4, 2.5), 0.9, 0.9)
    box('belki', (bx, 0, WZ - 0.2), (1.2, 3.0, 3.0))
    box('metal', (bx, 0, WZ), (1.35, 3.1, 0.6))
    cyl('metal', (bx - 0.2, 0, WZ), 1.2, 1.1, 8, None, (0, math.pi / 2, 0))
    # the great chain: over the rim's groove and down both sides into the glow
    m = 32
    pts = [Vector(rp(math.pi * k / m, WR + 0.1, 0)) for k in range(m + 1)]
    for k in range(m):
        q = (pts[k + 1] - pts[k]).to_track_quat('Z', 'X').to_matrix().to_4x4()
        w, t = (1.9, 0.6) if k % 2 else (0.6, 1.6)
        hull('lancuch', [(sa * w / 2, sb * t / 2, sc * 1.5) for sa in (-1, 1) for sb in (-1, 1) for sc in (-1, 1)],
             Matrix.Translation((pts[k] + pts[k + 1]) / 2) @ q)
    for sy in (-1, 1):
        chain((WX, sy * (WR + 0.1), WZ), (WX, sy * (WR + 0.1), SHAFT_Z + 0.5), 1.9, 3.2)
    for y in (-9.0,):                  # a slack chain from the hub
        chain((WX + 1.4, y * 0.33, WZ - 2.2), (WX + 1.0, y, SHAFT_Z + 0.6), 0.9, 3.2)


# ---------------------------------------------------------------- three levels of track
A0, A1, INC_R = -66.0, 112.0, 34.0
HIGH, MID, LOW = 28.0, 22.0, 11.3      # the high platform, the broken bridge, the crusher's siding
DECK_W = 5.6
BY = 20.0                              # the bridge's line
GAP0, GAP1 = 5.2, -7.4                 # where it broke


def inc_z(deg):
    """The incline: from the floor by the Meadows portal round the east wall, over the Ashen portal, to HIGH."""
    if deg <= 36:
        return 0.35 + 14.15 * max(0.0, (deg - A0) / (36 - A0))
    return min(HIGH, 14.5 + (HIGH - 14.5) * (deg - 36) / (A1 - 36))


def sweep(m, P, off, dz, w, h):
    """One continuous beam (w wide, h high) along the polyline, `off` to its left and `dz` up."""
    P = [Vector(p) for p in P]
    b = bmesh.new()
    rings = []
    for i, p in enumerate(P):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        n = Vector((-t.y, t.x, 0)).normalized()
        c = p + n * off + Vector((0, 0, dz))
        rings.append([b.verts.new(c + n * a * w / 2 + Vector((0, 0, u * h / 2))) for a, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for q, r in zip(rings, rings[1:]):
        for k in range(4):
            b.faces.new((q[k], q[(k + 1) % 4], r[(k + 1) % 4], r[k]))
    b.faces.new(list(reversed(rings[0])))
    b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def deck(P, seed, skip=(), torn_start=False, torn_end=False, width=None, gauge=3.3, step=2.05):
    rr = random.Random(seed)
    width = width or DECK_W
    L = [0.0]
    for a, b_ in zip(P, P[1:]):
        L.append(L[-1] + (b_ - a).length)

    def at(s):
        for i in range(len(P) - 1):
            if s <= L[i + 1] or i == len(P) - 2:
                t = (s - L[i]) / (L[i + 1] - L[i])
                return P[i].lerp(P[i + 1], t), (P[i + 1] - P[i]).normalized()

    n = max(1, int(L[-1] / step))
    for k in range(n):
        if k in skip:
            continue
        c, d = at((k + 0.5) * L[-1] / n)
        w = width + rr.uniform(-0.2, 0.5)
        end = (torn_end and k >= n - 3) or (torn_start and k < 3)
        off = 0.0
        if end:
            w *= rr.uniform(0.45, 0.8)
            off = rr.uniform(-1, 1)
        nrm = Vector((-d.y, d.x, 0)).normalized()
        box(('deski', 'stare', 'deski', 'drewno', 'lata')[rr.choice((0, 0, 1, 1, 2, 3, 3, 4))], c + nrm * off - Vector((0, 0, 0.15)),
            (step * 0.9, w, 0.3), (0, -math.asin(d.z), math.atan2(d.y, d.x) + rr.uniform(-0.04, 0.04)))
    e = width / 2 - 0.7
    for sd in (-1, 1):
        sweep('belki', P, sd * e, -0.8, 0.65, 0.95)
    rails(P, gauge, 0.18, 0, 0.26)


def bent(c, deg, z, seed, patched=False, half=2.1, bat=0.09):
    """A trestle bent under a deck: two battered posts, tiers of caps between them, one plain diagonal a tier."""
    with place((c[0], c[1], 0), rz=math.radians(deg)):   # local x across the track
        top = z - 1.25

        def hw(h):
            return half + (top - h) * bat * (1 if top < 12 else 12 / top)

        for sx in (-1, 1):
            beam('drewno', (sx * hw(0), 0, 0), (sx * half, 0, top), 0.95, 0.95)
            rock('kamien2', (sx * hw(0), 0, 0.1), (1.05, 1.05, 0.55), seed * 3 + sx + 1, 8)
        box('belki', (0, 0, top - 0.05), (2 * half + 1.7, 1.05, 0.75))
        k = max(1, round(top / 7.5))
        for i in range(k):
            z0, z1 = top * i / k, top * (i + 1) / k
            if i:
                box('belki', (0, 0, z0), (2 * hw(z0) - 0.8, 0.7, 0.7))
            if z1 - z0 > 3.0:
                s = 1 if (seed + i) % 2 else -1
                beam('stare', (-(hw(z0) - 0.2) * s, 0.55, z0 + 0.8), ((hw(z1) - 0.2) * s, 0.55, z1 - 0.8), 0.32, 0.65)
        if patched:
            x = hw(4.0)
            box('lata', (x, -0.6, 4.0), (0.8, 0.35, 3.6), (0, -bat, 0))
            for dz in (-1.2, 1.2):
                box('metal', (x - dz * bat, -0.05, 4.0 + dz), (1.3, 1.4, 0.28))


def handrail(pts, h=3.4, rope=True, m='belki'):
    """Posts at the points (deck height), a slack rope or a plank between their heads."""
    prev = None
    for p in pts:
        p = Vector(p)
        box(m, p + Vector((0, 0, h / 2 - 0.4)), (0.45, 0.45, h + 0.8))
        q = p + Vector((0, 0, h - 0.2))
        if prev:
            if rope:
                mid = (prev + q) / 2 - Vector((0, 0, 0.5))
                limb('lina', prev, mid, 0.14, 0.14, 3)
                limb('lina', mid, q, 0.14, 0.14, 3)
            else:
                beam('deski', prev, q, 0.25, 0.5)
        prev = q


def ladder(a, b_, side, w=1.6, step=1.1):
    a, b_, side = Vector(a), Vector(b_), Vector(side).normalized()
    for s in (-1, 1):
        beam('drewno', a + side * s * w / 2, b_ + side * s * w / 2, 0.3, 0.35)
    n = int((b_ - a).length / step)
    for k in range(1, n):
        c = a.lerp(b_, k / n)
        beam('stare', c - side * w / 2, c + side * w / 2, 0.24, 0.3)


def tracks():
    global G
    G = 'pochylnia'
    m = 17
    P = [pol(A0 + (A1 - A0) * i / m, INC_R, inc_z(A0 + (A1 - A0) * i / m)) for i in range(m + 1)]
    deck(P, 5, skip=(14, 27, 41))
    for k, a in enumerate((-42, -26, -10, 6, 22, 36, 48, 75, 111.5)):
        bent(pol(a, INC_R), a, inc_z(a), 100 + k, patched=k in (1, 4, 6))
    c = pol(-56, INC_R)
    box('belki', (c.x, c.y, 0.5), (5.6, 1.3, 1.0), (0, 0, math.radians(-56)))
    # long struts carry the span over the Ashen portal
    for a0, a1, z in ((74, 84, 14.5), (111, 101.5, 19.0)):
        for dr in (-2.1, 2.1):
            beam('drewno', pol(a0, INC_R + dr, z), pol(a1, INC_R + dr * 0.95, inc_z(a1) - 1.3), 0.8, 0.8)
    handrail([pol(a, INC_R - 2.9, inc_z(a)) for a in (-22, -11, 0, 11)])
    handrail([pol(a, INC_R - 2.9, inc_z(a)) for a in (22, 33, 44, 55, 66, 77, 88, 99, 109)])
    G = 'bocznica'                     # the low siding off the incline to the crusher
    S = [pol(13.5, 32.0, LOW), Vector((29.0, 10.6, LOW)), Vector((27.0, 13.2, LOW))]
    deck(S, 15, width=5.0)
    bent((26.9, 12.6), 40, LOW, 131, half=1.8)
    box('belki', (25.2, 15.6, LOW + 0.9), (4.6, 0.7, 0.8), (0, 0, math.radians(37)))

    G = 'most'
    # the bridge: from the wall gallery over the incline, across the hall, broken over the way
    E = [Vector((33.2, BY, MID)), Vector((26.0, BY, MID)), Vector((17.5, BY, MID)), Vector((11.5, BY, MID)), Vector((GAP0, BY, MID - 0.35))]
    W = [Vector((GAP1, BY, MID - 0.3)), Vector((-11.0, BY, MID)), Vector((-15.9, BY, MID))]
    deck(E, 9, skip=(4, 9), torn_end=True)
    deck(W, 10, torn_start=True)
    bent((11.2, BY), 90, MID, 111, patched=True)
    bent((-12.4, BY), 90, MID, 112, patched=True)
    for sy in (-1, 1):
        y = BY + sy * 2.1
        beam('drewno', (10.7, y, 14.6), (6.2, y, MID - 1.6), 0.7, 0.7)
        beam('drewno', (26.6 if sy < 0 else 23.0, y, 14.0), (19.2, y, MID - 1.2), 0.85, 0.85)
        beam('drewno', (-12.0, y, 15.0), (-8.2, y, MID - 1.6), 0.7, 0.7)
        beam('drewno', (11.6, y, 14.0), (17.0, y, MID - 1.2), 0.75, 0.75)
        splinter((GAP0, y, MID - 1.1), (-1, 0, -0.15), 0.35, 2.4, 50 + sy, n=5)
        splinter((GAP1, y, MID - 1.1), (1, 0, -0.15), 0.35, 2.2, 53 + sy, n=5)
    # torn rails: two curl down from the stub, one reaches out over the gap
    for y, a in ((BY - 1.65, ((GAP1, 0), (-5.6, -0.5), (-4.4, -1.9), (-4.0, -3.8))), (BY + 1.65, ((GAP1, 0), (-4.8, -0.3), (-2.6, -1.0))),
                 (BY + 1.65, ((GAP0, 0), (3.4, -0.7), (2.4, -2.3)))):
        for p, q in zip(a, a[1:]):
            beam('szyna', (p[0], y, MID - 0.1 + p[1]), (q[0], y, MID - 0.1 + q[1]), 0.35, 0.3)
    handrail([(x, BY - 2.9, MID) for x in (26.5, 21.5, 16.5, 11.5, 7.5)])
    handrail([(x, BY + 2.9, MID) for x in (21.5, 16.5, 11.5, 7.5)])
    handrail([(x, BY - 2.9, MID) for x in (-9.2, -13.0, -16.0)])

    G = 'tory'
    rails([(-5.05, -42.4, 0), (-3.0, -25, 0), (0, 0, 0), (-1.4, 21, 0), (-2.8, 42.3, 0)], 4.4, 0.24, 3.4)
    f = pol(A0, INC_R)
    rails([(-4.8, -40.5, 0), (-2.4, -36.2, 0), (2.0, -34.2, 0), (7.5, -33.2, 0), (f.x, f.y, 0.3)], 3.3, 0.24, 2.8, 0.26)
    box('belki', (6.4, -36.6, 0.4), (1.4, 1.0, 0.8), (0, 0, 0.5))
    beam('metal', (6.4, -36.6, 0.7), (7.3, -36.1, 3.4), 0.22)
    blob('znak', (7.35, -36.07, 3.5), (0.35, 0.35, 0.35), 3, 8)


def platform():
    """The high platform at 28: a U round the lift tower, half of it out over the glowing shaft."""
    global G
    G = 'pomost'
    z = HIGH
    parts = ((-15.9, -9.6, 21.6, 33.6), (-24.4, -15.9, 29.6, 33.6), (-31.0, -24.1, 20.0, 29.6))
    rr = random.Random(41)
    for i, (x0, x1, y0, y1) in enumerate(parts):
        n = round((y1 - y0) / 1.5)
        for k in range(n):
            if (i, k) in ((0, 1), (2, 3)):
                continue
            y = y0 + (k + 0.5) * (y1 - y0) / n
            box(('deski', 'stare', 'drewno', 'deski', 'lata')[(k * 2 + i) % 5], ((x0 + x1) / 2 + rr.uniform(-0.15, 0.15), y, z - 0.15),
                (x1 - x0, (y1 - y0) / n - 0.12, 0.32), (0, 0, rr.uniform(-0.012, 0.012)))
        for x in (x0 + 0.6, x1 - 0.6):
            beam('belki', (x, y0 + 0.1, z - 0.85), (x, y1 - 0.1, z - 0.85), 1.0, 0.8)
    for y in (22.2, 28.6):
        box('belki', (-20.2, y + 0.4, z - 1.75), (22.4, 0.9, 0.9))
    # carried by two tall posts on the floor, and by struts out of the wall and the shaft
    for x, y in ((-11.9, 25.6), (-12.9, 33.0)):
        limb('drewno', (x, y, -0.1), (x, y, z - 1.3), 0.95, 0.8, 6)
        rock('kamien2', (x, y, 0.1), (1.5, 1.5, 0.8), 700 + int(-x), 9)
        for h in (6.0, 15.0):
            cyl('metal', (x, y, h), 1.05, 0.4, 6)
        beam('belki', (x, y, z - 7.0), (x - 3.9, y, z - 1.6), 0.7, 0.7)
    for y in (22.6, 29.0):
        beam('drewno', (-34.8, y - 1.5, 15.0), (-25.0, y, z - 2.2), 1.0, 1.0)
        beam('belki', (-35.2, y - 1.5, z - 2.0), (-30.6, y, z - 1.6), 0.9, 0.9)
    # railings: planks on the west lookout and the east side, the south edge over the bridge open at the ladder
    handrail([(-30.7, 27.8, z), (-30.7, 24.0, z), (-30.7, 20.3, z), (-27.4, 20.3, z), (-24.4, 20.3, z)], rope=False)
    handrail([(-15.6, 21.9, z), (-13.9, 21.9, z)], rope=False)
    handrail([(-9.9, 21.9, z), (-9.9, 25.6, z), (-9.9, 28.4, z)], rope=False)
    ladder((-12.2, 21.2, MID), (-12.2, 21.6, z + 2.8), (1, 0, 0))
    # a windlass-man's corner: lanterns, a barrel, coiled chain, a cart at the track's end
    for x, y in ((-30.7, 20.3), (-9.9, 21.9)):
        lamp((x, y, z + 4.4), 1.0, 420)
    barrel((-29.6, 27.6, z), 2.9, 1.1)
    crate((-28.4, 25.4, z + 1.1), 2.2, 0.3)
    rails([(-12.75, 31.5, z), (-22.6, 31.5, z)], 3.3, 0.18, 0, 0.26)
    box('belki', (-23.6, 31.5, z + 0.8), (0.8, 4.0, 0.9))
    cart((-19.6, 31.5, z + 0.2), (0, 0, 0), True, 12)


def gallery():
    """The second level: a wall gallery with rails at 22 along the east wall; the broken bridge starts from it."""
    global G
    G = 'galeria'
    z, r = MID, 38.9
    P = [pol(a, r, z) for a in (-10, -2, 6, 14, 22, 31)]
    rr = random.Random(33)
    n = 17
    for k in range(n):
        a = -10 + 41 * (k + 0.5) / n
        if k in (4, 5, 11):
            continue
        box(('deski', 'stare', 'drewno')[k % 3], pol(a, r, z - 0.15), (4.0 + rr.uniform(-0.2, 0.4), 1.5, 0.28),
            (0, 0, math.radians(a) + rr.uniform(-0.05, 0.05)))
    for dr in (-1.4, 1.4):
        sweep('belki', P, dr, -0.65, 0.5, 0.7)
    rails(P, 2.6, 0.18, 0, 0.24)
    for a in (-8, 3, 14, 26):          # brackets out of the wall
        beam('belki', pol(a, 42.2, z - 1.3), pol(a, 37.0, z - 1.3), 0.8, 0.8)
        beam('drewno', pol(a, 42.0, z - 6.6), pol(a, 37.6, z - 1.6), 0.7, 0.7)
    handrail([pol(a, 37.1, z) for a in (-9, 1, 10)])
    a = 20.0
    ladder(pol(a, 36.4, inc_z(a)), pol(a, 36.9, z + 2.6), pol(a + 90, 1))
    q = pol(1, r, z + 0.05)            # a small tub left on the gallery
    with place(q, rz=math.radians(91)):
        hull('rdza', [(sx * (1.3 if k < 1 else 1.7), sy * (0.9 if k < 1 else 1.25), k) for sx in (-1, 1) for sy in (-1, 1) for k in (0.7, 2.3)])
        box('metal', (0, 0, 0.6), (2.6, 1.5, 0.35))
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl('metal', (sx * 0.85, sy * 1.2 + 0.1, 0.5), 0.45, 0.22, 7, None, (math.pi / 2, 0, 0))
        cluster((0.3, 0, 2.2), (0, 0, 1), 3, 0.6, 482)


def footing():
    """Broken rock along the foot of the wall, so that props and terrain meet softly."""
    global G
    G = 'glazy'
    rr = random.Random(44)
    for k, a in enumerate((-52, -44, -30, -17, -4, 9, 22, 34, 42, 112, 124, 140, 152, 164, 194, 206, 220, 234, 247)):
        s = rr.uniform(1.7, 3.2)
        p = pol(a, 41.4, s * 0.25)
        rock(('skala', 'skala2')[k % 2] if a < 40 or a > 170 else ('skala_c', 'skala_c2')[k % 2], p, (s, s, s * rr.uniform(0.9, 1.5)), 660 + k, 8)
        if -60 < a < 40:
            rock('kamien2' if k % 3 else 'skala2', pol(a + rr.uniform(3, 6), 39.4, 0.2), (1.0, 0.9, 0.8), 680 + k, 8)


def train():
    global G
    G = 'wozki'
    # the ore train that ran off the broken bridge: one cart still up, one over the edge, one hanging under it
    cart((14.6, BY, MID + 0.2), (0, 0, math.pi), True, 11)
    cart((7.0, BY, MID + 0.35), (0.03, 0.30, math.pi), True, 1)
    cart((2.7, BY + 0.2, MID - 5.2), (0.0, 1.32, math.pi - 0.1), False, 9)
    chain((11.5, BY, MID + 1.5), (10.0, BY, MID + 2.2), 0.5, 0.8)
    chain((4.0, BY, MID + 0.6), (1.5, BY + 0.1, MID - 2.2), 0.55, 0.8)
    # the runaway train at the incline's foot
    cart((13.6, -24.6, 0.05), (0.07, 0.05, 0.75), True, 2, 3)
    cart((19.0, -19.6, 2.3), (1.75, 0.05, 0.6), False, 3)
    cart((23.4, -14.0, 0.35), (0.38, -0.1, 1.25), True, 4)
    chain((15.8, -22.6, 1.3), (17.0, -21.6, 0.8), 0.4, 0.7)
    rr = random.Random(6)
    for k in range(18):                # spilled ore
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.5, 3.6)
        rock(('ruda', 'miedz', 'skala2', 'ruda', 'miedz2')[k % 5], (18.6 + d * math.cos(a), -21.8 + d * math.sin(a), 0.2),
             (0.75, 0.65, 0.55), 160 + k, 7)
    cluster((17.6, -20.8, 0.2), (0, 0, 1), 4, 0.8, 5)
    cyl('metal', (13.0, -20.6, 0.0), 0.75, 0.3, 8, None, (0.15, 0, 0))   # a lost wheel
    cart((17.6, 11.8, 0), (0, 0, -0.75), True, 7)                        # waiting under the crusher's spout



# ---------------------------------------------------------------- crusher, hut
def crusher():
    global G
    G = 'kruszarka'
    with place(pol(38, 28.6), rz=face_in(38)):
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('drewno', (sx * 3.0, sy * 2.6, 4.6), (0.95, 0.95, 9.2))
            box('belki', (sx * 3.0, 0, 4.0), (0.8, 5.4, 1.0))
            box('belki', (sx * 3.0, 0, 8.9), (0.8, 5.6, 0.8))
        for sy in (-1, 1):
            box('belki', (0, sy * 2.6, 6.1), (6.8, 0.7, 0.7))
            box('belki', (0, sy * 2.6, 9.0), (6.8, 0.7, 0.7))
        # two stone rollers with chiselled teeth and iron tyres
        for sy, tn in ((-1.45, 0.0), (1.45, 0.4)):
            cyl('kamien', (-2.35, sy, 4.3), 1.38, 4.7, 12, None, (0, math.pi / 2, 0))
            for dx in (-2.4, 2.1):
                cyl('metal', (dx, sy, 4.3), 1.5, 0.3, 12, None, (0, math.pi / 2, 0))
            cyl('metal', (-3.8, sy, 4.3), 0.4, 7.6, 6, None, (0, math.pi / 2, 0))
            for k in range(6):
                a = tn + k * math.pi / 3
                box('kamien2', (0, sy + 1.4 * math.cos(a), 4.3 + 1.4 * math.sin(a)), (4.0, 0.42, 0.42), (a, 0, 0))
        # hopper
        for sx in (-1, 1):
            hull('deski', [(sx * x, y, z) for x, y, z in ((2.6, -2.2, 8.6), (2.6, 2.2, 8.6), (1.9, -1.2, 6.2), (1.9, 1.2, 6.2),
                                                         (2.85, -2.2, 8.6), (2.85, 2.2, 8.6), (2.15, -1.2, 6.2), (2.15, 1.2, 6.2))])
        for sy in (-1, 1):
            hull('stare', [(x, sy * y, z) for x, y, z in ((-2.8, 2.2, 8.6), (2.8, 2.2, 8.6), (-2.1, 1.2, 6.2), (2.1, 1.2, 6.2),
                                                         (-2.8, 2.45, 8.6), (2.8, 2.45, 8.6), (-2.1, 1.45, 6.2), (2.1, 1.45, 6.2))])
        for k in range(4):
            rock(('ruda', 'miedz', 'skala2', 'miedz2')[k], (-1.6 + k * 1.05, 0.2 * (k % 2), 8.2), (1.0, 1.0, 0.7), 200 + k, 8)
        # wooden gears on the side, a crank wheel of twelve teeth each
        for sy, r in ((-1.45, 1.5), (1.45, 1.5)):
            cyl('stare', (3.65, sy, 4.3), r - 0.1, 0.45, 10, None, (0, math.pi / 2, 0))
            for k in range(9):
                a = k * 2 * math.pi / 9 + (0.35 if sy > 0 else 0)
                box('belki', (3.88, sy + r * math.cos(a), 4.3 + r * math.sin(a)), (0.45, 0.42, 0.5), (a - math.pi / 2, 0, 0))
        # spout and the crushed ore under it
        hull('stare', [(x, y, z) for x in (-1.9, 1.9) for y, z in ((1.6, 2.7), (-2.9, 1.5), (1.6, 2.45), (-2.9, 1.25))])
        for sx in (-1, 1):
            hull('deski', [(sx * x, y, z) for x in (1.8, 2.0) for y, z in ((1.6, 3.2), (-2.9, 2.1), (1.6, 2.5), (-2.9, 1.3))])
        ore_heap((0.4, -4.1, 0), 1.7, 1.5, 22, 7)
        lamp((-3.0, -3.45, 6.9), 0.9, 230)
        box('belki', (-3.0, -3.4, 5.85), (0.7, 0.9, 0.3))


def hut():
    global G
    G = 'chata'
    A, F, W, D, H = -32.0, 14.0, 7.4, 6.6, 5.5
    LZ = inc_z(-19.5)                    # the incline's deck at the ladder's foot
    with place(pol(A, 33.8), rz=face_in(A)):
        # stilts: the inner pair splinted where a cart hit it
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('drewno', (sx * 3.2, sy * 3.0, (F - 0.8) / 2), (0.95, 0.95, F - 0.8))
                rock('kamien2', (sx * 3.2, sy * 3.0, 0.15), (1.0, 1.0, 0.6), 230 + sx + 3 * sy, 8)
            beam('belki', (sx * 3.2, -3.3, F - 1.2), (sx * 3.2, 3.3, F - 1.2), 0.8, 0.7)
            beam('stare', (sx * 3.2 + 0.5, -2.9 * sx, 8.0), (sx * 3.2 + 0.5, 2.9 * sx, F - 1.6), 0.3, 0.55)
        for sy in (-1, 1):
            beam('belki', (-3.7, sy * 3.0, F - 0.75), (3.7, sy * 3.0, F - 0.75), 0.7, 0.7)
            for sx in (-1, 1):
                beam('belki', (sx * 3.0, sy * 3.0, F - 3.2), (sx * 1.1, sy * 3.0, F - 1.0), 0.45, 0.45)
        box('lata', (-2.65, -3.05, 3.0), (0.35, 0.8, 3.6), (0, 0.04, 0))
        for z in (1.8, 4.2):
            box('metal', (-3.05, -3.0, z), (1.35, 1.2, 0.28))
        splinter((-3.2, -3.5, 3.2), (0.2, -1, 0.5), 0.3, 0.9, 77)
        # floor with the side landing (north)
        for k in range(9):
            x = -6.1 + k * 1.22
            box('deski' if k % 3 else 'stare', (x, 0, F - 0.25), (1.14, D + 0.7 - (0.8 if k % 4 == 1 else 0), 0.3))
        box('belki', (-6.3, 0, F - 0.7), (0.5, D, 0.6))
        for sy in (-1, 1):
            beam('belki', (-3.3, sy * 2.9, F - 3.6), (-6.2, sy * 2.9, F - 0.8), 0.45, 0.45)
            box('belki', (-6.35, sy * 3.1, F + 1.5), (0.4, 0.4, 3.2))
        beam('stare', (-3.7, -3.3, F + 2.9), (-6.4, -3.15, F + 2.8), 0.25, 0.4)
        # walls: planks between corner posts
        n = 7
        for sy in (-1, 1):
            for k in range(n):
                x = -W / 2 + (k + 0.5) * W / n
                win = sy < 0 and k in (2, 3, 4)
                m = ('deski', 'stare', 'drewno', 'deski')[(k * 3 + sy) % 4]
                if win:
                    box(m, (x, sy * D / 2, F + 0.75), (W / n - 0.05, 0.3, 1.5))
                    box(m, (x, sy * D / 2, F + 4.75), (W / n - 0.05, 0.3, 1.5))
                else:
                    box(m, (x, sy * D / 2, F + H / 2), (W / n - 0.05, 0.3, H))
        for sx in (-1, 1):
            for k in range(6):
                y = -D / 2 + (k + 0.5) * D / 6
                m = ('stare', 'deski', 'drewno')[(k + sx) % 3]
                hole = (sx > 0 and k in (2, 3)) or (sx < 0 and k in (1, 2))
                top = F + H + 2.4 * (1 - abs(y) / (D / 2 + 0.6))
                if hole and sx > 0:
                    box(m, (sx * W / 2, y, F + 0.8), (0.3, D / 6 - 0.05, 1.6))
                    boxr(m, sx * W / 2 - 0.15, sx * W / 2 + 0.15, y - D / 12 + 0.03, y + D / 12 - 0.03, F + 3.9, top)
                elif hole:
                    boxr(m, sx * W / 2 - 0.15, sx * W / 2 + 0.15, y - D / 12 + 0.03, y + D / 12 - 0.03, F + 4.7, top)
                else:
                    boxr(m, sx * W / 2 - 0.15, sx * W / 2 + 0.15, y - D / 12 + 0.03, y + D / 12 - 0.03, F, top)
            for sy in (-1, 1):
                box('belki', (sx * W / 2, sy * D / 2, F + H / 2), (0.6, 0.6, H + 0.1))
        # lit windows (one plain pane, no bars) and the door
        box('okno', (0, -D / 2 + 0.05, F + 2.75), (3.1, 0.2, 2.5))
        for z in (1.45, 4.05):
            box('belki', (0, -D / 2 - 0.12, F + z), (3.7, 0.5, 0.32))
        for sx in (-1, 1):
            box('belki', (sx * 1.7, -D / 2 - 0.12, F + 2.75), (0.32, 0.45, 2.6))
            box('drewno', (sx * 2.45, -D / 2 - 0.3, F + 2.75), (1.15, 0.18, 2.5), (0, 0, sx * 0.25))
        box('okno', (W / 2 - 0.05, 0, F + 2.75), (0.2, 2.1, 2.3))
        for z in (1.5, 4.0):
            box('belki', (W / 2 + 0.12, 0, F + z), (0.45, 2.7, 0.3))
        box('dach2', (-W / 2, -1.1, F + 2.3), (0.35, 2.1, 4.7))
        box('okno', (-W / 2 - 0.12, -1.1, F + 3.3), (0.12, 0.8, 0.8))
        # gable roof along local x, a few shingles gone, a stove pipe
        for sy in (-1, 1):
            a = math.atan2(2.6, D / 2 + 0.7)
            Lr = math.hypot(2.6, D / 2 + 0.7)
            for k in range(4):
                t = (k + 0.5) / 4
                y = sy * (D / 2 + 0.7) * (1 - t)
                z = F + H - 0.2 + 2.6 * t + 0.25
                sh = 0.9 if (k == 1 and sy < 0) else 0
                box('dach' if k % 2 else 'dach2', (-sh, y, z), (W + 1.3 - 2 * sh, Lr / 4 + 0.35, 0.3), (-sy * a + sy * 0.1, 0, 0))
        box('belki', (0, 0, F + H + 2.65), (W + 1.5, 0.5, 0.4))
        cyl('metal', (2.2, 1.6, F + H + 0.8), 0.45, 3.3, 6)
        cyl('metal', (2.2, 1.6, F + H + 3.7), 0.75, 0.4, 6, 0.2)
        lamp((-4.45, -2.6, F + 3.4), 0.8, 150)
        box('metal', (-4.1, -2.6, F + 4.3), (0.9, 0.2, 0.2))
        # ladder from the landing down to the incline
        ladder((-7.6, 0.9, LZ), (-6.7, 0.9, F + 2.4), (0, 1, 0))
        LIGHTS.append((tuple(XF @ Vector((0, -5.2, F + 2.7))), 160, WARM))


# ---------------------------------------------------------------- timber sets, veins, story, cave-in, both sides
def patched_post(x, y, h, t, seed, patch=True):
    """A thick prop; `patch`: a crack splinted with pale boards and iron bands."""
    rr = random.Random(seed)
    limb('belki' if seed % 2 else 'drewno', (x, y, -0.2), (x + rr.uniform(-0.2, 0.2), y, h), t * 0.72, t * 0.62, 6)
    if patch:
        z = h * rr.uniform(0.35, 0.5)
        for sx in (-1, 1):
            box('lata', (x + sx * t * 0.55, y - t * 0.35, z), (0.35, 0.7, 4.0), (0, 0.03 * sx, 0))
        for dz in (-1.4, 1.3):
            cyl('metal', (x, y, z + dz), t * 0.86, 0.3, 6)


def portal(deg, seed, r=39.6):
    """The timber set where the passage opens into the hall: 20.4 clear, 17 high."""
    with place(pol(deg, r), rz=face_in(deg)):
        for sx in (-1, 1):
            patched_post(sx * 10.2, 0, 17.0, 1.7, seed + sx, (sx > 0) == (deg < 0))
            beam('belki', (sx * 9.7, 0, 12.6), (sx * 6.2, 0, 16.9), 0.9, 0.9)
            rock('kamien2', (sx * 10.4, -0.1, 0.2), (1.7, 1.7, 0.9), seed + 9 + sx, 9)
        box('drewno', (0, 0, 17.8), (24.0, 1.9, 1.7))
        box('belki', (0, 0.2, 19.3), (21.0, 1.4, 1.2))
        if deg < 0:                    # lagging boards over the cap
            for k in range(4):
                for j in range(2):
                    if (k, j) == (2, 1):
                        continue
                    box(('stare', 'drewno', 'belki')[(k + 2 * j) % 3], (-7.8 + k * 5.2 + 0.8 * j, 0.7 + 0.3 * j, 20.4 + j * 1.3),
                        (5.1 - j, 0.4, 1.2), (0.08, 0.02 * (k % 3 - 1), 0))


PROPS = (-46, -17, 36.5, 118, 145, 168, 192, 215, 236)


def frames():
    global G
    G = 'stemple'
    portal(DS, 300)
    portal(DN, 320)
    # great props along the walls and the roof's spokes to a ring
    ring_r, ring_z = 11.0, 40.3
    for k, a in enumerate(PROPS):
        p = pol(a, 40.7)
        west = 140 < a < 220
        patched_post(p.x, p.y, 36.0, 1.75, 340 + k, k in (1, 5))
        top = pol(a, 39.8, 36.6)
        end = pol(a, ring_r, ring_z)
        if a == 236:                    # broken by the cave-in: the stub, torn
            q = top.lerp(end, 0.3)
            beam('drewno', top, q, 1.6, 1.6)
            splinter(q, end - top, 0.6, 3.2, 61, n=5)
            beam('drewno', top.lerp(end, 0.66) - Vector((0, 0, 1.6)), end, 1.6, 1.6)
            splinter(top.lerp(end, 0.66) - Vector((0, 0, 1.6)), top - end, 0.6, 2.6, 62, n=4)
            continue
        beam('drewno' if k % 2 else 'belki', top, end, 1.6, 1.6)
        beam('belki', pol(a, 40.1, 29.5), pol(a, 32.5, 37.2), 0.95, 0.95)
    for k in range(10):
        a0, a1 = 36 * k, 36 * (k + 1)
        beam('belki', pol(a0, ring_r, ring_z + 0.2), pol(a1, ring_r, ring_z + 0.2), 1.5, 1.8)
    # lanterns on the portals
    for deg in (DS, DN):
        for sx in (-1, 1):
            with place(pol(deg, 39.6), rz=face_in(deg)):
                box('belki', (sx * 9.75, -1.5, 8.0), (0.8, 1.8, 0.35))
                lamp((sx * 9.75, -1.8, 9.15), 1.2, 430)
    # big lanterns on the walls and on the incline's posts: the levels read in the dark
    for a, r, z in ((-17, 39.0, 13.0), (168, 38.8, 20.0), (192, 38.8, 14.0), (215, 38.8, 20.0), (36.5, 39.0, 31.0), (118, 39.0, 36.0)):
        p = pol(a, r)
        box('belki', (p.x, p.y, z), (2.2, 0.9, 0.4), (0, 0, math.radians(a)))
        q = pol(a, r - 0.6, z + 1.35)
        lamp(q, 1.2, 420)
    for a in (-22, 11, 44, 77):
        lamp(pol(a, INC_R - 2.9, inc_z(a) + 4.1), 0.85, 240)
    for x, y in ((11.5, BY - 2.9), (26.5, BY - 2.9), (-13.0, BY - 2.9)):
        lamp((x, y, MID + 4.1), 0.85, 260)


def vein(deg, z0, z1, slope, seed, w=1.6, cr=5, r=23.2):
    """A band of ore in the wall: broken dark rock, copper and green ore lumps, blue crystals growing inward."""
    rr = random.Random(seed)
    n = max(3, int((z1 - z0) / 2.6))
    for i in range(n):
        t = (i + 0.5) / n
        a = deg + slope * (t - 0.5) + rr.uniform(-1.5, 1.5)
        p = pol(a, r, lerp(z0, z1, t))
        rock('skala2' if i % 2 else 'skala', p, (w * 1.25, w * 1.25, 1.5), seed * 5 + i, 9)
        for k in range(2):
            q = pol(a + rr.uniform(-3.6, 3.6), r - w * rr.uniform(0.75, 1.0), p.z + rr.uniform(-0.8, 0.8))
            rock(('miedz', 'miedz', 'miedz2')[k], q, (0.75, 0.7, 0.6), seed * 13 + i * 3 + k, 7)
    for k in range(cr):
        t = (k + 0.5) / cr
        a = deg + slope * (t - 0.5)
        cluster(pol(a, r - w * 0.8, lerp(z0, z1, t)), -pol(a, 1), 3, rr.uniform(0.7, 1.05), seed + 70 + k)
    c = pol(deg, r - w - 1.6, (z0 + z1) / 2)
    LIGHTS.append((tuple(c), 110, (0.3, 0.55, 1.0)))


def shard(a, r, z, L, rad, tilt, side, m):
    """A great crystal out of the wall at angle a, leaning into the hall by `tilt` (0 straight up, 1 straight out)."""
    v = -pol(a, 1) * tilt + pol(a + 90, 1) * side + Vector((0, 0, 1.0 - 0.6 * tilt))
    crystal(pol(a, r, z), v, L, rad, m)


def crystals():
    """The crystal wall: right of the Ashen portal, floor to roof, blue with copper."""
    global G
    G = 'krysztaly'
    rr = random.Random(77)
    for k in range(20):                # the dark ribs it grows from
        a = 46 + 31 * ((k * 0.618) % 1)
        s = rr.uniform(2.4, 4.0)
        rock(('skala2', 'skala', 'skala_c2')[k % 3], pol(a, 42.0, 0.5 + k * 1.75), (s, s, s * 0.95), 900 + k, 10)
    # (angle, height, length, radius, tilt, side, material)
    big = [(53, 0.5, 15.5, 2.3, 0.42, 0.10, 'krysztal'), (58, 0.5, 11.0, 1.8, 0.75, 0.30, 'krysztal_m'), (62, 0.5, 13.5, 2.0, 0.50, -0.12, 'krysztal'),
           (67, 0.5, 10.0, 1.6, 0.70, -0.25, 'krysztal2'), (49, 0.5, 9.5, 1.5, 0.60, 0.45, 'krysztal2'), (72, 0.5, 9.0, 1.4, 0.55, -0.35, 'krysztal_m'),
           (56, 5.0, 10.0, 1.7, 0.95, 0.20, 'krysztal'), (64, 5.5, 9.0, 1.5, 0.95, -0.10, 'krysztal_m'), (60, 3.0, 8.5, 1.4, 1.10, 0.05, 'krysztal'),
           (70, 5.0, 8.0, 1.3, 0.90, -0.30, 'krysztal'), (51, 7.5, 6.5, 1.2, 0.85, 0.30, 'krysztal')]
    for a, z, L, rad, t, s, m in big:
        shard(a, 41.0, z, L, rad, t, s, m)
        for j in range(1):             # a family round each foot
            shard(a + rr.uniform(-3.2, 3.2), 40.6, z + rr.uniform(-0.2, 1.2), L * rr.uniform(0.3, 0.55), rad * rr.uniform(0.35, 0.6),
                  t + rr.uniform(0.0, 0.5), s + rr.uniform(-0.5, 0.5), ('krysztal', 'krysztal2', m)[int(a) % 3])
    # the front rank: a mound of great shards on the floor before the incline, between the bridge and the portal
    for k, (a, r) in enumerate(((52, 31.0), (57, 29.6), (63, 30.4), (69, 31.0), (60, 32.0), (54, 28.6))):
        rock(('skala2', 'skala_c2')[k % 2], pol(a, r, 0.4), (2.6, 2.6, 1.7), 925 + k, 9)
    for x, y, L, rad, vx, vy, m in ((15.6, 26.0, 14.5, 2.1, -0.10, -0.06, 'krysztal'), (13.0, 27.6, 11.0, 1.7, -0.36, -0.02, 'krysztal2'), (18.2, 24.8, 11.5, 1.7, 0.10, -0.16, 'krysztal2'),
                                    (17.2, 26.6, 9.0, 1.5, 0.25, 0.05, 'krysztal_m'), (12.0, 28.4, 8.0, 1.4, -0.62, -0.10, 'krysztal_m'), (14.6, 24.4, 8.0, 1.4, -0.30, -0.42, 'krysztal'),
                                    (17.4, 23.4, 6.0, 1.1, 0.02, -0.60, 'krysztal_m'), (12.6, 25.8, 5.5, 1.0, -0.75, -0.40, 'krysztal'), (16.0, 23.4, 4.4, 0.8, -0.15, -0.80, 'krysztal2'),
                                    (11.2, 29.6, 5.0, 0.9, -0.60, 0.30, 'krysztal'), (19.8, 24.2, 6.0, 1.0, 0.42, -0.35, 'krysztal')):
        crystal((x, y, 0.2), (vx, vy, 1.0), L, rad, m)
    # over the incline it climbs on to the roof
    for k in range(17):
        a = 45 + 33 * ((k * 0.618 + 0.2) % 1)
        z = 21.5 + k * 0.95
        shard(a, 41.4, z, min(rr.uniform(8.0, 13.5), (41.0 - z) * 1.25), rr.uniform(1.1, 2.0), rr.uniform(0.45, 0.95), rr.uniform(-0.45, 0.45),
              ('krysztal', 'krysztal2', 'krysztal_m', 'krysztal', 'krysztal2')[k % 5])
    for k in range(16):                # copper ore between
        a = 46 + 31 * ((k * 0.618 + 0.5) % 1)
        rock(('miedz', 'miedz', 'miedz2')[k % 3], pol(a, 39.7, rr.uniform(0.6, 33)), (1.25, 1.15, 1.0), 930 + k, 8)
    for a, z, e, c in ((42, 9, 700, BLUE), (76, 8, 420, BLUE), (60, 20, 160, BLUE), (59, 3, 200, COPPER)):
        LIGHTS.append((tuple(pol(a, 26.0, z)), e, c))


def veins():
    global G
    G = 'zyly'
    # bigger clusters round the hall: behind the wheel, by the lift, over the hut, over the Meadows portal
    for a, z, s, n, seed in ((156, 8, 2.3, 6, 1), (181, 21, 2.7, 7, 2), (203, 7, 2.4, 6, 3), (225, 26, 2.0, 5, 4), (131, 6, 2.5, 7, 5), (126, 19, 1.9, 5, 6),
                             (-35, 27, 2.2, 6, 7), (-2, 30, 2.2, 6, 8), (24, 32, 2.0, 5, 9), (-100, 29, 2.1, 6, 10)):
        c = pol(a, 40.9, z)
        rock('skala2', pol(a, 41.6, z), (s * 1.6, s * 1.6, s * 1.4), 950 + seed, 10)
        cluster(c, -pol(a, 1) + Vector((0, 0, 0.35)), n, s, 960 + seed)
        for k in range(0, 4, 2 if seed != 2 else 1):
            rock(('miedz', 'miedz2')[k // 2 % 2], pol(a + (k - 1.5) * 2.2, 40.2, z + (-1) ** k * s * 0.8), (1.0, 0.9, 0.85), 980 + seed * 5 + k, 7)
        LIGHTS.append((tuple(pol(a, 34.0, z)), 260, BLUE))


def story():
    global G
    G = 'slady'
    # the bench by the shaft's fence: six helmets set down in a row, seven picks leaning beneath, one lantern
    with place((-2.6, -20.4, 0)):
        x, y0, y1 = -12.6, -15.4, -5.9
        beam('deski', (x, y0, 2.1), (x, y1, 2.1), 0.35, 1.7)
        for y in (y0 + 0.8, (y0 + y1) / 2, y1 - 0.8):
            box('belki', (x, y, 0.97), (1.4, 0.5, 1.95))
        for k in range(7):
            y = y0 + 1.0 + k * 1.28
            if k == 6:
                lamp((x, y + 0.15, 3.15), 0.85, 170)
            else:
                m = 'helm' if k % 3 else 'helm2'
                cyl('skora', (x, y, 2.28), 0.72, 0.16, 8, None, (0, 0, 0.3 * k))
                cyl(m, (x, y, 2.42), 0.58, 0.32, 8, 0.52)
                cyl(m, (x, y, 2.74), 0.52, 0.34, 8, 0.24)
                box('metal', (x + 0.55, y, 2.72), (0.25, 0.3, 0.3))
            # pick: head down on the floor, the handle leaning on the bench
            yy = y - 0.5
            beam('stare', (x + 1.75, yy, 0.25), (x + 0.75, yy, 3.35), 0.2, 0.24)
            hull('szyna', [(x + 1.55 + dx, yy + dy, 0.18 + dz) for dx in (-0.12, 0.16) for dy, dz in
                           ((-0.35, 0.0), (0.35, 0.0), (-0.35, 0.36), (0.35, 0.36))] +
                 [(x + 1.6, yy - 1.0, 0.45), (x + 1.6, yy + 0.95, 0.4)])
    # tally marks scratched in a smooth slab: groups of four and a slant
    with place((-19.0, -34.8, 0), rz=math.radians(40), rx=-0.1):
        hull('skala', [(-2.6, 0.4, -0.3), (2.5, 0.4, -0.3), (2.3, 0.4, 6.4), (-1.9, 0.4, 7.3), (-2.4, -0.4, -0.3), (2.4, -0.4, -0.3),
                       (2.1, -0.35, 6.1), (-1.7, -0.35, 6.9), (0, -0.35, 7.3), (-2.9, 1.6, -0.3), (2.9, 1.6, -0.3), (0, 1.5, 7.2)])

        def chalk(x0, z0, x1, z1):         # a flat stroke, a tenth of a stud wide
            d = Vector((x1 - x0, 0, z1 - z0)).normalized() * 0.055
            n = Vector((-d.z, 0, d.x))
            facing('kreda', [Vector((x0, -0.47, z0)) - n, Vector((x1, -0.47, z1)) - n, Vector((x1, -0.47, z1)) + n, Vector((x0, -0.47, z0)) + n], (0, -9, z0))

        for row in range(4):
            for g in range(3 if row < 3 else 1):
                bx = -1.75 + g * 1.28
                z = 5.7 - row * 1.15
                for s in range(4 if row < 3 else 3):
                    chalk(bx + s * 0.24 - 0.03 * (s % 3 - 1), z - 0.39, bx + s * 0.24 + 0.03 * (s % 3 - 1), z + 0.39)
                if row < 3:
                    chalk(bx - 0.14, z - 0.32, bx + 0.86, z + 0.3)
    # the boarded-up side tunnel with its warning
    with place(pol(119, 40.6), rz=face_in(119)):
        box('czern', (0, 0.9, 3.6), (5.6, 0.4, 7.4))
        for sx in (-1, 1):
            patched_post(sx * 3.1, 0.3, 7.4, 0.95, 350 + sx, sx > 0)
        box('belki', (0, 0.2, 7.9), (7.8, 1.1, 1.0))
        for k, (z, t) in enumerate(((0.9, 0.05), (2.2, -0.07), (3.3, 0.09), (4.7, -0.04), (5.9, 0.11))):
            box(('stare', 'deski', 'lata', 'stare', 'drewno')[k], (0.15 * (k % 2), -0.35, z), (7.0 - 0.5 * (k % 3), 0.3, 0.95), (0, t, 0))
            for sx in (-1, 1):
                box('metal', (sx * 2.95, -0.53, z - sx * 3 * math.sin(t)), (0.2, 0.12, 0.2))
        # the sign: a pale board with invented signs in red: jaws of stone closing, three falling chips, claw strokes
        with place((0, -0.75, 4.3), ry=-0.07):
            box('kreda', (0, 0, 0), (4.8, 0.25, 2.9))

            def tooth(x, z, w, h):
                hull('znak', [(x - w, y, z) for y in (-0.2, -0.1)] + [(x + w, y, z) for y in (-0.2, -0.1)] +
                     [(x + 0.06, y, z + h) for y in (-0.2, -0.1)])

            box('znak', (0, -0.15, 1.12), (2.9, 0.1, 0.16))
            for k in range(5):
                tooth(-1.16 + k * 0.58, 1.06, 0.25, -0.62 - 0.12 * (k % 2))
            for k in range(4):
                tooth(-0.87 + k * 0.58, -0.62, 0.25, 0.5 + 0.12 * (k % 2))
            box('znak', (0, -0.15, -0.68), (2.9, 0.1, 0.14))
            for k in range(3):
                box('znak', (-0.5 + k * 0.5, -0.15, -1.1), (0.22, 0.1, 0.22), (0, math.pi / 4, 0))
            for sx in (-1, 1):
                for k in range(3):
                    beam('znak', (sx * 2.0 - 0.18, -0.15, 0.75 - k * 0.55), (sx * 2.0 + 0.18, -0.15, 0.45 - k * 0.55), 0.1, 0.13)
        rock('skala2', (-3.6, -0.6, 0.4), (1.2, 1.0, 1.0), 360, 9)
        lamp((3.1, -1.05, 6.1), 0.85, 200)
        box('belki', (3.1, -0.9, 5.1), (0.7, 1.1, 0.3))
    # stores under the incline: sacks, crates, barrels
    for k, (a, r) in enumerate(((-6, 38.0), (-3, 36.4))):
        p = pol(a, r)
        sack((p.x, p.y, 0), 1.0, (0, 0, k), 370 + k)
    for a, r, s in ((22, 38.0, 2.6), (24.5, 35.8, 2.2), (-24, 28.6, 2.4)):
        p = pol(a, r)
        crate((p.x, p.y, s / 2), s, a * 0.1)
    p = pol(22, 38.0)
    crate((p.x - 0.2, p.y + 0.3, 3.6), 1.9, 0.9)
    for a, r in ((9, 28.0), (12, 27.0)):
        p = pol(a, r)
        barrel((p.x, p.y, 0), 2.9, 1.1)


def cavein():
    global G
    G = 'zawal'
    rr = random.Random(12)
    # the fall: great slabs against the wall and down the shaft's south end, jamming the wheel
    for k, (x, y, z, s) in enumerate(((-27.0, -30.6, 2.0, 4.8), (-31.0, -25.6, 1.6, 3.9), (-23.4, -33.4, 2.4, 3.6), (-28.4, -28.4, 7.2, 3.6),
                                      (-25.2, -32.2, 8.2, 2.8), (-31.8, -24.8, 7.0, 2.7), (-28.6, -29.6, 12.4, 2.6), (-26.6, -25.6, 0.0, 3.2),
                                      (-20.4, -30.4, 0.6, 2.0))):
        rock('skala' if k % 2 else 'skala2', (x, y, z), (s * 0.95, s * 0.8, s * 0.95), 420 + k, 11)
    # the torn chimney: jagged rocks round a hole of pale daylight
    c = Vector((CHIM[0], CHIM[1], 40.4))
    poly('swit', [(c.x + 3.0 * math.cos(-k * 1.0472), c.y + 3.0 * math.sin(-k * 1.0472), 41.4) for k in range(6)])
    for k in range(10):
        a = k * 0.6283
        r = 3.7 + rr.uniform(-0.2, 0.6)
        rock('skala' if k % 2 else 'skala2', (c.x + r * math.cos(a), c.y + r * math.sin(a), 40.6), (1.9, 1.6, rr.uniform(1.4, 2.6)), 440 + k, 9)
    for k in range(5):                  # roots that came down with it
        a = 1.2 + k * 1.3
        p = c + Vector((2.6 * math.cos(a), 2.6 * math.sin(a), 0))
        q = p + Vector((rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), -rr.uniform(4, 7)))
        limb('korzen', p, q, 0.4, 0.24, 4)
        limb('korzen', q, q + Vector((rr.uniform(-0.9, 0.9), rr.uniform(-0.9, 0.9), -rr.uniform(2.5, 5))), 0.24, 0.0, 4)
    for k in range(9):
        rock('skala2', (rr.uniform(-22, -17), rr.uniform(-36, -29.5), 0.2), (0.9, 0.75, 0.7), 460 + k, 7)
    LIGHTS.append(((CHIM[0] + 0.8, CHIM[1] + 1.0, 12.0), 520, DAY))


def fern(c, s, seed):
    rr = random.Random(seed)
    n = 6
    for k in range(n):
        a = 2 * math.pi * k / n + rr.uniform(-0.25, 0.25)
        d = Vector((math.cos(a), math.sin(a), 0))
        sd = Vector((-d.y, d.x, 0))
        L = s * rr.uniform(1.5, 2.3)
        p0 = Vector(c)
        p1 = p0 + d * L * 0.5 + Vector((0, 0, L * 0.62))
        p2 = p0 + d * L + Vector((0, 0, L * 0.38))
        m = 'paproc' if k % 2 else 'paproc2'
        w = 0.36 * s
        hull(m, [p0, p0 + sd * 0.08, p1 + sd * w, p1 - sd * w, p1 + Vector((0, 0, 0.12))])
        hull(m, [p1 + sd * w, p1 - sd * w, p2, p1 + Vector((0, 0, 0.12))])


def flat_patch(m, c, r, z, seed, k=0.7, n=9):
    rr = random.Random(seed)
    poly(m, [(c[0] + r * rr.uniform(0.8, 1.1) * math.cos(6.2832 * i / n), c[1] + k * r * rr.uniform(0.8, 1.1) * math.sin(6.2832 * i / n), z)
             for i in range(n)])


def meadow_side():
    global G
    G = 'laki'
    rr = random.Random(15)
    for k, (a, r, s) in enumerate(((-78, 40.6, 3.0), (-75, 38.8, 1.8), (-59, 41.0, 2.8), (-114, 40.6, 2.6))):
        p = pol(a, r)
        rock('skala', (p.x, p.y, 0.8), (s, s, s * 1.2), 500 + k, 10)
        rock('mech', (p.x, p.y, 0.8 + s * 0.75), (s * 0.85, s * 0.85, s * 0.5), 510 + k, 9)
    spots = ((8.4, -38.8, 1.5), (13.4, -38.4, 1.3), (11.2, -35.4, 1.1), (17.6, -36.6, 1.6), (20.6, -34.0, 1.2), (24.6, -31.6, 1.5), (28.4, -27.4, 1.3),
             (9.0, -29.4, 1.0), (22.4, -28.0, 1.2), (31.0, -24.0, 1.4), (-14.8, -39.0, 1.6), (-17.0, -37.6, 1.2), (-21.6, -35.4, 1.2))
    for k, (x, y, s) in enumerate(spots):
        fern((x, y, 0.05), s, 520 + k)
    # roots feeling their way down over the portal
    with place(pol(DS, 38.6), rz=face_in(DS)):
        for k in range(12):
            x = -10.6 + k * 1.95 + rr.uniform(-0.5, 0.5)
            L = rr.uniform(3.0, 8.0) if abs(x) > 4.5 else rr.uniform(1.5, 3.4)
            p = Vector((x, 0.2, 20.4))
            for j in range(3):
                q = p + Vector((rr.uniform(-0.7, 0.7), rr.uniform(-0.3, 0.2), -L / 3 - 0.4))
                limb('korzen', p, q, 0.32 - 0.09 * j, 0.23 - 0.09 * j if j < 2 else 0.0, 4)
                p = q
            if k % 2:
                blob('mech2', (x, 0.1, 20.6), (1.6, 0.9, 0.7), 540 + k, 8)
    for k, (a, z) in enumerate(((-74, 10.0), (-62, 21.0), (-112, 12.0), (-118, 23.0), (-66, 8.0), (-52, 30.0), (-84, 27.0), (-106, 25.0), (-40, 17.0))):
        blob('mech' if k % 2 else 'mech2', pol(a, 42.3, z), (2.7, 2.7, 1.9), 580 + k, 10)
        for j in range(3):             # moss hanging in tongues
            q = pol(a + (j - 1) * 2.0, 40.6, z + rr.uniform(-0.3, 0.5))
            limb('mech2' if k % 2 else 'mech', q, q - Vector((0, 0, rr.uniform(3.4, 7.4))), 0.8, 0.0, 4)
    for k, a in enumerate((-80, -70, -58, -48, -34)):   # thick roots along the wall
        p = pol(a, 40.6, 38.0)
        for j in range(4):
            q = p + Vector((rr.uniform(-2.6, 2.6), rr.uniform(-0.6, 0.6), -rr.uniform(3.6, 7.4)))
            limb('korzen', p, q, 0.52 - 0.12 * j, 0.40 - 0.12 * j if j < 3 else 0.0, 5)
            p = q
    rock('skala2', pol(-72.5, 41.6, 30.6), (2.6, 2.6, 1.6), 599, 10)
    # the seep: water down the wall right of the portal into a pool
    p = pol(-72.5, 40.8, 30.0)
    for j, (dz, w) in enumerate(((9, 1.3), (8, 1.7), (12.8, 2.1))):
        q = p + Vector((rr.uniform(-0.3, 0.3), 0.55, -dz))
        beam('potok', p, q, 0.25, w, math.radians(17.5))
        p = q
    for k, (x, y, r) in enumerate(((11.6, -36.8, 3.6), (6.2, -21.0, 2.4), (-10.4, -20.0, 2.0), (1.6, -28.4, 1.6))):
        flat_patch('mech2', (x + 0.3, y - 0.2), r * 1.3, 0.05, 550 + k)
        flat_patch('woda', (x, y), r, 0.08, 555 + k)
    for k in range(9):
        a, r = rr.choice((-76, -64, -58, -50, -44, -118)) + rr.uniform(-3, 3), rr.uniform(37.4, 39.6)
        p = pol(a, r)
        h = rr.uniform(0.6, 1.5)
        cyl('grzyb', (p.x, p.y, 0), 0.16, h, 5)
        cyl('grzyb', (p.x, p.y, h), 0.6, 0.45, 6, 0.12)
    LIGHTS.append(((11, -34, 9), 700, (0.45, 1.0, 0.72)))


def ashen_side():
    global G
    G = 'popioly'
    rr = random.Random(17)
    # warm rock swelling out beside the north portal, embers in its cracks
    for k, (a, r, z, s) in enumerate(((79, 41.0, 1.6, 3.2), (78, 42.0, 8.0, 3.0), (79, 41.6, 15.0, 2.8), (109, 41.2, 1.8, 3.2), (108, 42.0, 8.4, 3.0),
                                      (109, 41.6, 16.0, 2.8), (94, 42.4, 26.0, 4.2), (86, 42.4, 30.5, 3.2), (102, 42.4, 31.0, 3.4))):
        rock('skala_c' if k % 2 else 'skala_c2', pol(a, r, z), (s * 0.85, s * 0.85, s * 1.35), 600 + k, 11)
        if k in (0, 1, 3, 4, 6):
            u = pol(a + 90, 1)
            p = pol(a, r - s * 0.86, z - s * 0.9)
            for j in range(4):
                q = p + u * rr.uniform(-0.9, 0.9) + Vector((0, 0, s * 0.45))
                beam('zar', p, q, 0.22, 0.3)
                p = q
    # dry floor: cracked plates over a dull ember
    for cx, cy, rx, ry, sd in ((8.4, 32.0, 5.0, 3.6, 1), (-9.6, 35.4, 3.6, 2.8, 2), (-8.4, 23.0, 3.4, 4.4, 3), (7.6, 24.4, 4.4, 3.2, 4)):
        flat_patch('zar', (cx, cy), rx * 0.9, 0.03, 620 + sd, ry / rx)
        LIGHTS.append(((cx, cy, 1.6), 60, HOT))
        for i in range(-1, 2):
            for j in range(-1, 2):
                u, v = (i + 0.5 * (j % 2) - 0.25 + rr.uniform(-0.2, 0.2)) / 1.35, (j + rr.uniform(-0.2, 0.2)) / 1.35
                if u * u + v * v > 1.35:
                    continue
                x, y = cx + u * rx, cy + v * ry
                w, d = rx / 2.1, ry / 2.1
                hull('skala_c' if (i + j) % 2 else 'skala_c2',
                     [(x + sa * w * rr.uniform(0.6, 0.9), y + sb * d * rr.uniform(0.6, 0.9), z) for sa in (-1, 1) for sb in (-1, 1)
                      for z in (0.02, rr.uniform(0.08, 0.16))])
    for k, (a, r) in enumerate(((78, 37.4), (110, 38.4), (84, 40.0), (104, 40.4))):
        p = pol(a, r)
        blob('popiol', (p.x, p.y, 0.0), (3.0, 2.3, 0.9), 640 + k, 12)
    LIGHTS.append(((5, 35, 7), 420, (1.0, 0.45, 0.18)))
    LIGHTS.append(((-8, 34, 7), 300, (1.0, 0.45, 0.18)))


# ---------------------------------------------------------------- render-only context: the rock shell, passages, people
def shell_group(name):
    global G
    G = 'ctx_' + name


def context_scene():
    """The hall as World/TunnelWriter would carve it (r 42, h 42, two 20 x 18 passages), a little rough like terrain."""
    rr = random.Random(9)
    ha = math.degrees(math.asin(10 / HR))
    spans = [(DS + ha, DN - ha, 26, False), (DN - ha, DN + ha, 7, True), (DN + ha, DS + 360 - ha, 24, False), (DS - ha, DS + ha, 7, True)]
    ang = []
    door = []
    for a0, a1, n, d in spans:
        for i in range(n):
            ang.append(a0 + (a1 - a0) * i / n)
            door.append(d)
    n = len(ang)
    zs = [-0.5, 4.5, 9, 13.5, 18, 23, 28, 33, 38, 42.4]
    edge = {i for i in range(n) if door[i] or door[i - 1]}
    grid = [[None] * len(zs) for _ in range(n)]
    for i in range(n):
        for j, z in enumerate(zs):
            r = HR + 0.35 + (0 if i in edge and z <= 18 else rr.uniform(0, 2.4)) - (2.4 if j == len(zs) - 1 else 0)
            zz = z + (0 if j == 0 or z == 18 else rr.uniform(-1.0, 1.0)) + (0.6 if j == len(zs) - 1 else 0)
            grid[i][j] = pol(ang[i], r, zz)
    for i in range(n):
        shell_group('w%02d' % i)
        k = (i + 1) % n
        warm = 40 < ang[i] < 150
        for j in range(len(zs) - 1):
            if door[i] and zs[j] < 18:
                continue
            m = rr.choice(('c_ciep', 'c_ciep2', 'c_skala')) if warm else rr.choice(('c_skala', 'c_skala2', 'c_skala3'))
            for tri in ((grid[i][j], grid[k][j], grid[k][j + 1]), (grid[i][j], grid[k][j + 1], grid[i][j + 1])):
                facing(m, tri, (0, 0, 16))
    shell_group('roof')
    prev = [grid[i][-1] for i in range(n)]
    for r in (30, 20, 10):
        cur = [pol(ang[i], r, 42.8 + rr.uniform(-0.6, 1.8)) for i in range(n)]
        for i in range(n):
            k = (i + 1) % n
            m = rr.choice(('c_skala', 'c_skala2', 'c_skala3'))
            facing(m, (prev[i], prev[k], cur[k]), (0, 0, 16))
            facing(m, (prev[i], cur[k], cur[i]), (0, 0, 16))
        prev = cur
    for i in range(n):
        facing('c_skala2', (prev[i], prev[(i + 1) % n], (0, 0, 43.6)), (0, 0, 16))
    for k in range(34):
        q = pol(rr.uniform(0, 360), rr.uniform(0, 34), 44.0)
        rock(('c_skala', 'c_skala2', 'c_skala3')[k % 3], q, (rr.uniform(4, 7), rr.uniform(3.5, 6), rr.uniform(1.8, 3.4)), 800 + k, 12)
    # floor with the shaft left open (a fan round its outline)
    shell_group('floor')
    c = Vector((-26.5, 0, 0))
    far = [c + (Vector((*p, 0)) - c).normalized() * 160 for p in SHAFT]
    for i in range(len(SHAFT)):
        k = (i + 1) % len(SHAFT)
        facing('c_ziemia', [(*SHAFT[i], 0), (*SHAFT[k], 0), far[k], far[i]], (0, 0, 20))
    for k in range(50):
        x, y = rr.uniform(-12, 34), rr.uniform(-40, 40)
        flat_patch('c_ziemia2' if y < 8 else 'c_ziemia3', (x, y), rr.uniform(1.8, 4.2), 0.012 + 0.0004 * k, 700 + k)
    # the two passages with the generator's timber sets, rails and lanterns
    for tag, p0, p1 in (('s', (-4.97, -41.7), (-9.8, -82)), ('n', (-2.77, 41.9), (-5.8, 88))):
        a, b_ = Vector((*p0, 0)), Vector((*p1, 0))
        d = (b_ - a).normalized()
        L = (b_ - a).length
        with place(a, rz=math.atan2(d.y, d.x) - math.pi / 2):     # local y along the passage, away from the hall
            shell_group('p' + tag)
            m = 10
            prof = [(-10, -0.5), (-10.3, 6), (-10.2, 12), (-9.6, 18), (-3, 18.6), (4, 18.3), (9.6, 18), (10.2, 11), (10.3, 5), (10, -0.5)]
            rows = [[Vector((x + (rr.uniform(-0.3, 0.3) if 0 < s else 0), s * L / m, z + (rr.uniform(-0.3, 0.3) if 0 < s and z > 0 else 0)))
                     for x, z in prof] for s in range(m + 1)]
            for s in range(m):
                for q in range(len(prof) - 1):
                    mt = rr.choice(('c_skala', 'c_skala2', 'c_skala3') if tag == 's' else ('c_ciep', 'c_ciep2', 'c_skala2'))
                    facing(mt, (rows[s][q], rows[s][q + 1], rows[s + 1][q + 1]), (0, s * L / m, 8))
                    facing(mt, (rows[s][q], rows[s + 1][q + 1], rows[s + 1][q]), (0, s * L / m, 8))
            poly('czern', [(-12, L, -1), (12, L, -1), (12, L, 20), (-12, L, 20)])
            for sx in (-2.2, 2.2):
                beam('c_szyna', (sx, 0.5, 0.24), (sx, L, 0.24), 0.35, 0.3)
            y = 1.5
            while y < L:
                box('c_drewno', (0, y, 0.06), (6, 0.9, 0.22))
                y += 3.4
            for y in (11, 27):
                for sx in (-1, 1):
                    box('c_drewno', (sx * 9.1, y, 8.4), (1.3, 1.3, 16.8))
                box('c_drewno', (0, y, 17), (20, 1.4, 1.3))
            for y, sx in ((8, 1), (20, -1), (32, 1)):
                box('c_ogien', (sx * 9.4, y, 10), (0.8, 0.8, 1.2))
                LIGHTS.append((tuple(XF @ Vector((sx * 8.4, y, 10))), 260, WARM))
    shell_group('ludzie')
    for fx, fy, fz, frz in FIGS:
        with place((fx, fy, fz), rz=frz):
            for sx in (-1, 1):
                box('c_man', (sx * 0.4, 0, 1.0), (0.65, 0.65, 2.0))
                box('c_man', (sx * 1.0, 0, 2.95), (0.5, 0.6, 2.0))
            box('c_man', (0, 0, 3.0), (1.4, 0.75, 2.1))
            box('c_man2', (0, 0, 4.6), (0.9, 0.9, 1.0))


FIGS = [(-6.5, -9.0, 0, 0.4), (7.5, 12.5, 0, 2.2), (-13.2, 25.0, HIGH, 0.4), (32.6, 7.9, 12.2, 1.6)]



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
    ctx = g.startswith('ctx_')
    lo = [min(v.co[i] for v in out.verts) for i in range(3)]
    hi = [max(v.co[i] for v in out.verts) for i in range(3)]
    org = Vector() if ctx else Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = g if ctx else 'sztolnia_' + g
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


def check_fit(objs):
    """The hall's rules: nothing past the wall or over the roof, nothing solid on the walking line."""
    way = [(-5.05, -42), (0, 0), (-2.8, 42)]
    for o in objs:
        far = top = 0
        block = []
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            if p.z > 0:
                far = max(far, math.hypot(p.x, p.y))
            top = max(top, p.z)
            if 0.45 < p.z < 10.2 and math.hypot(p.x, p.y) < 38:
                a, b_ = (way[0], way[1]) if p.y < 0 else (way[1], way[2])
                x = a[0] + (b_[0] - a[0]) * (p.y - a[1]) / (b_[1] - a[1])
                if abs(p.x - x) < 9:
                    block.append((round(p.x, 1), round(p.y, 1), round(p.z, 1)))
        print('  FIT %-20s r %.1f top %.1f way %d %s' % (o.name, far, top, len(block), block[:4]))
        near = [round(math.hypot(p.x - 4, p.y + 1), 1) for p in (o.matrix_world @ v.co for v in o.data.vertices) if 0.4 < p.z < 14]
        if near and min(near) < 17:
            print('      plaza: %.1f studs from its middle' % min(near))


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def sunbeam(coll):
    """Render only: the dusty shaft of daylight under the cave-in (a Beam in the game)."""
    b = bmesh.new()
    top, bot = Vector((CHIM[0], CHIM[1], 41.2)), Vector((-18.4, -32.0, 0.1))
    n = 14
    ra = [[c + Vector((r * math.cos(6.2832 * i / n), r * math.sin(6.2832 * i / n), 0)) for i in range(n)] for c, r in ((top, 2.2), (bot, 4.2))]
    vs = [[b.verts.new(p) for p in ring] for ring in ra]
    for i in range(n):
        b.faces.new((vs[0][i], vs[0][(i + 1) % n], vs[1][(i + 1) % n], vs[1][i]))
    me = bpy.data.meshes.new('ctx_beam')
    b.to_mesh(me)
    b.free()
    m = bpy.data.materials.new('ctx_beam')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin('#BFD6F2'), 1)
    em.inputs['Strength'].default_value = 0.9
    lw = nt.nodes.new('ShaderNodeLayerWeight')      # thin at the rim, denser in the middle
    lw.inputs[0].default_value = 0.35
    mth = nt.nodes.new('ShaderNodeMath')
    mth.operation = 'MULTIPLY_ADD'
    mth.inputs[1].default_value, mth.inputs[2].default_value = -0.045, 0.036
    mth.use_clamp = True
    nt.links.new(lw.outputs['Facing'], mth.inputs[0])
    nt.links.new(mth.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    me.materials.append(m)
    ob = bpy.data.objects.new('ctx_beam', me)
    ob.visible_shadow = False
    coll.objects.link(ob)


def render_all(ctx):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.cycles.sample_clamp_indirect = 4.0
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = int(1280 * RES), int(800 * RES)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.9'))
    w = bpy.data.worlds.new('dark')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin('#1A2136'), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    for i, (p, e, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = e * (4.0 if col == WARM else 6.0 if col[2] < 0.2 else 2.5), col, 0.5
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    # the game's cool ambient inside the rock (no shadows)
    for p, e in (((6, -20, 22), 8500), ((6, 18, 22), 6500), ((-8, 0, 25), 6500), ((-4, -58, 9), 700), ((-3, 60, 9), 700)):
        L = bpy.data.lights.new('amb', 'POINT')
        L.energy, L.color, L.shadow_soft_size, L.use_shadow = e, (0.62, 0.72, 1.0), 4.0, False
        o = bpy.data.objects.new('amb', L)
        o.location = p
        o.visible_glossy = False
        sc.collection.objects.link(o)
    sky = bpy.data.objects.new('sky', bpy.data.lights.new('sky', 'SUN'))      # cutaway views only
    sky.data.energy, sky.data.color, sky.data.angle = 3.2, (0.62, 0.72, 1.0), 0.6
    sky.rotation_euler = Euler((math.radians(38), 0, math.radians(75)), 'XYZ')
    sc.collection.objects.link(sky)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((14.5, -36.5, 14.5), (-9.0, 12.0, 12.5), 15.0),    # (1) the whole hall from the south-east
        ((104.0, -40.0, 92.0), (-1.0, -0.5, 9.0), 34),      # (2) cutaway 3/4: roof and near walls lifted off
        ((4.5, 17.0, 8.0), (-10.0, -14.0, 12.5), 14.5),         # (3) coming in from the Ashen side
        ((-7.6, -56.0, 5.6), (-3.6, 0.0, 11.5), 19),        # (4) player's eye in the Meadows passage
        ((-10.8, 6.5, 6.0), (11.5, 25.5, 13.5), 17),        # (5) the crystal wall, the hanging train
        ((0, 0, 200), (0, 0.001, 0), 0),                    # (6) plan
        ((-9.8, 29.0, 34.5), (4.0, -8.0, 8.0), 15),         # (7) down from the high platform
        ((-6.0, -14.0, 6.0), (-22.0, -34.0, 6.0), 18),      # (8) detail: helmets, cave-in
        ((-2.0, 6.0, 6.0), (-19.0, 34.0, 12.0), 18),        # (9) detail: lift tower, boarded tunnel
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = 'PERSP' if lens else 'ORTHO'
        if lens:
            cam.data.lens = lens
        else:
            cam.data.ortho_scale = 144.0
            cam.rotation_euler = (0, 0, 0)
        cam.data.clip_start, cam.data.clip_end = 0.3, 500
        cam.data.shift_y = 0.0
        for o in ctx:                                      # the cutaway hides what stands before the camera
            hide = False
            if i in (2, 6):
                hide = o.name in ('ctx_roof', 'ctx_ps') or o.name == 'ctx_pn'
                if o.name.startswith('ctx_w') and i == 2:
                    c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
                    hide = Vector((c.x, c.y)).dot(Vector((loc[0], loc[1])).normalized()) > 4
            o.hide_render = hide
        sky.hide_render = i not in (2, 6)
        sc.render.filepath = os.path.join(OUT, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath, flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in (shaft, lift, big_wheel, tracks, gallery, footing, train, platform, crusher, hut, frames, crystals, veins, story, cavein, meadow_side, ashen_side):
        f()
    sc = bpy.context.scene
    model = bpy.data.collections.new('stara_sztolnia')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-20s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    ref = marker(model)
    bpy.context.view_layer.update()
    check_fit(objs)
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [(tuple(round(c, 1) for c in p), 'warm' if col == WARM else 'blue' if col[2] > 0.9 else 'zar') for p, _, col in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(OUT, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        coll = bpy.data.collections.new('scena')
        sc.collection.children.link(coll)
        ctx = [build_group(g, BM[g], coll) for g in sorted(BM)]
        sunbeam(coll)
        render_all(ctx)


main()
