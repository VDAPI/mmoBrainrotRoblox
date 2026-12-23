"""Stara Sztolnia v01 (swiat.stara-sztolnia): the winch hall of the Old Adit (lvl 45 shortcut, Whispering Meadows ->
Burnt Wastes), an interior set that dresses the REAL hall of Data/Terrain/Tunnels `stara_sztolnia`.

The hall (measured with Logic/TunnelWay): a round room, middle world (2478, -1010), floor y 13, radius 24, 24 studs
floor to roof. The passage (20 wide, 18 high) comes in from the Meadows at Blender (-2.8, -23.6) and goes out to the
Ashen side at (-1.6, 24.2). Everything here stays inside r 24 and under 23.6; the walking line (9 studs each side of
the way) carries only flat rails, and the floor's middle is open for fights.

West: a timber winding wheel 30 studs across, half sunk in its shaft, chains going down into a faint orange glow, on
its axle a drum with a stuck lift platform. East: a trestle incline climbing from the floor along the wall to 12 studs,
then a rail bridge over the way, broken in the middle (a jump), with a cart hanging over the gap; the foreman's hut on
stilts over the incline; the stone-roller crusher under its top; a derailed cart train at its foot. South-west: a
cave-in that jammed the wheel, dusty daylight on a row of helmets and picks and a slab of tally marks. North-west: a
boarded-up side tunnel with a warning in invented signs. Copper and blue crystal veins, patched timber sets. The south
is damp (roots, ferns, moss, puddles), the north dry and cracked with warm rock.

Units: 1 Blender unit = 1 stud. Origin = middle of the hall on its floor. Blender Z up, the GLB is Y up; +Y is the
way on to the Ashen side (rot 180 in Data/WorldModels). One object per element group (sztolnia_<group>), the marker
cube `world_old_adit_01__ref` at the origin. The shaft goes 17 studs under the floor (a hole in the terrain, WPISY.md).
The rock shell, passages and people in the renders are not in the GLB.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 1.0]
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
    'miedz': '#D27A3E', 'miedz2': '#4E9C84', 'krysztal': '#2F8CF0', 'krysztal2': '#2456B4', 'ruda': '#4A4240',
    # light
    'ogien': '#FFB35C', 'okno': '#F4B862', 'zar': '#FF6A1E', 'zar2': '#B43C12', 'swit': '#BFD6F2',
    # damp side
    'mech': '#55803E', 'mech2': '#416A34', 'paproc': '#5F9A48', 'paproc2': '#477C3C', 'korzen': '#5A4636',
    'woda': '#1E3440', 'grzyb': '#C8D8C0',
    # signs, helmets, hut
    'kreda': '#D8D4C8', 'znak': '#B8482E', 'helm': '#8C7A5A', 'helm2': '#6C7078', 'skora': '#5E4230',
    'dach': '#4B3A35', 'dach2': '#3A2D29', 'worek': '#A8966E', 'beczka': '#6E5A44', 'obrecz': '#3A3634', 'popiol': '#7C7470',
}
EMIT = {'ogien': 5.0, 'okno': 1.4, 'zar': 8.0, 'zar2': 3.0, 'krysztal': 0.9, 'krysztal2': 0.3, 'swit': 3.0}
ROUGH = {'woda': 0.06, 'metal': 0.5, 'szyna': 0.35, 'miedz': 0.3, 'krysztal': 0.15, 'krysztal2': 0.15,
         'lancuch': 0.45, 'helm2': 0.4}
METAL = {'metal': 0.5, 'szyna': 0.7, 'miedz': 0.7, 'lancuch': 0.6, 'helm2': 0.5}
CTX = {'c_skala': '#4A505C', 'c_skala2': '#414754', 'c_skala3': '#545A66', 'c_ciep': '#5A463F', 'c_ciep2': '#4C3A35',
       'c_ziemia': '#5C5044', 'c_ziemia2': '#4E4840', 'c_ziemia3': '#66503F', 'c_drewno': '#4E3727',
       'c_szyna': '#5C5E66', 'c_ogien': '#FFB35C', 'c_man': '#3C4560', 'c_man2': '#B08A68'}
EMIT.update({'c_ogien': 5.0})
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261223)
LIGHTS = []
HR, HH = 24.0, 24.0             # the hall's radius and height (Data/Terrain/Tunnels)
DS, DN = -96.8, 93.8            # where the passage meets the hall (degrees, Meadows and Ashen side)
WX, WZ, WR = -17.0, 4.5, 15.0   # the wheel: plane x = WX, axle height, radius
SHAFT = [(-21, -16), (-14.5, -16), (-14.5, -4.5), (-10.6, -4.5), (-10.6, 4.5), (-14.5, 4.5), (-14.5, 16), (-21, 16)]
SHAFT_Z = -17.0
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
    cyl('metal', (x, y, z - 0.85 * s), 0.6 * s, 0.25 * s, 6)
    for k in range(3):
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
            for sx in (-1, 1):
                beam('metal', (sx * 1.5, sy * 1.3, 1.3), (sx * 1.7, sy * 1.78, 3.7), 0.18, 0.4)
        for sx in (-1, 1):
            box('metal', (sx * 2.76, 0, 3.75), (0.28, 3.5, 0.35))
            box('metal', (sx * 2.9, 0, 1.35), (0.7, 0.7, 0.5))
        box('belki', (0, 0, 1.05), (5.0, 2.0, 0.4))
        k = 0
        for sx in (-1, 1):
            for sy in (-1, 1):
                if k < wheels:
                    cyl('metal', (sx * 1.4, sy * 1.55 + 0.15, 0.75), 0.75, 0.3, 8, None, (math.pi / 2, 0, 0))
                k += 1
        if load:
            for k in range(5):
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
        for i in range(len(P) - 1):
            def off(j):
                t = (P[min(j + 1, len(P) - 1)] - P[max(j - 1, 0)])
                n = Vector((-t.y, t.x, 0)).normalized()
                return P[j] + n * sd * gauge / 2 + Vector((0, 0, z))
            beam('szyna', off(i), off(i + 1), 0.35, w)
    if sleepers:
        for i in range(len(P) - 1):
            d = P[i + 1] - P[i]
            n = max(1, round(d.length / sleepers))
            for k in range(n):
                c = P[i].lerp(P[i + 1], (k + 0.5) / n)
                box(sm, (c.x, c.y, c.z + 0.06), (0.9, gauge + 1.5, 0.22), (0, 0, math.atan2(d.y, d.x) + R.uniform(-0.05, 0.05)))


# ---------------------------------------------------------------- the shaft and the lift
def shaft():
    global G
    G = 'szyb'
    n = len(SHAFT)
    levels = [(0.0, 'szyb'), (-3.4, 'skala2'), (-9.0, 'skala_c2'), (SHAFT_Z, None)]
    for i in range(n):
        a, b_ = Vector((*SHAFT[i], 0)), Vector((*SHAFT[(i + 1) % n], 0))
        t = (b_ - a).normalized()
        inward = Vector((-t.y, t.x, 0))          # the outline runs counter-clockwise
        for (z0, m), (z1, _) in zip(levels, levels[1:]):
            facing(m, [a + Vector((0, 0, z0)), b_ + Vector((0, 0, z0)), b_ + Vector((0, 0, z1)), a + Vector((0, 0, z1))],
                   (a + b_) / 2 + inward * 5 + Vector((0, 0, z0)))
        # timber cribbing round the shaft's mouth
        for k in range(3):
            if (i * 3 + k) % 7 == 5:
                continue
            c = (a + b_) / 2 + inward * 0.35 + Vector((0, 0, -0.55 - k * 1.15))
            L = (b_ - a).length
            box('belki' if (i + k) % 2 else 'drewno', c, (L, 0.8, 1.0), (0, 0, math.atan2(t.y, t.x)))
        # ledges of the raw rock on the walls below
        L = (b_ - a).length
        rr = random.Random(i + 40)
        for k in range(int(L / 4) + 1):
            c = a.lerp(b_, rr.uniform(0.1, 0.9)) + Vector((0, 0, rr.uniform(-14, -5)))
            rock('skala_c2' if c.z < -8 else 'skala2', c, (1.3, 1.3, 1.6), 60 + i * 9 + k, 8)
    poly('szyb', [(x, y, SHAFT_Z) for x, y in SHAFT])
    # the Ashen heat: glowing cracks between dark plates
    poly('zar2', [(x * 0.99 - 0.1, y * 0.98, SHAFT_Z + 0.1) for x, y in SHAFT])
    rr = random.Random(7)
    for k in range(9):
        y = -14 + k * 3.5
        beam('zar', (-20.6, y + rr.uniform(-1, 1), SHAFT_Z + 0.25), (-14.9, y + rr.uniform(-1.5, 1.5), SHAFT_Z + 0.25), 0.3, 0.7)
    for k in range(18):
        y = -15 + k * 1.8
        rock('szyb', (rr.uniform(-20, -15.6), y, SHAFT_Z + 0.2), (1.35, 1.0, 0.7), 90 + k, 8)
    for z, e in ((-12, 1100), (-3.0, 620)):
        for y in (-9, 7):
            LIGHTS.append(((-17.8, y, z), e, (1.0, 0.36, 0.1)))
    # kerb beams and the fence on the hall's side, one bay torn away
    for (x0, y0), (x1, y1) in (((-14.1, -16), (-14.1, -4.6)), ((-14.1, 4.6), (-14.1, 12.8)), ((-10.6, 4.9), (-14, 4.9)),
                               ((-10.6, -4.9), (-14, -4.9))):
        beam('drewno', (x0, y0, 0.35), (x1, y1, 0.35), 0.8, 0.8)
    for i, y in enumerate((-15.3, -12.0, -8.7, -5.3, 5.3, 8.9, 12.4)):
        h = 3.6 if i != 5 else 1.9
        box('belki', (-14.0, y, h / 2), (0.6, 0.6, h), (0, 0, 0.1 * i))
        if i == 5:
            splinter((-14.0, y, h), (0.1, 0, 1), 0.25, 1.3, 31)
    for y0, y1 in ((-15.6, -8.6), (-8.8, -5.0)):
        beam('stare', (-13.85, y0, 3.3), (-13.85, y1, 3.35), 0.3, 0.55)
        beam('stare', (-13.85, y0, 1.9), (-13.85, y1, 1.8), 0.25, 0.45)
    beam('stare', (-13.8, 5.0, 3.3), (-13.3, 8.4, 0.5), 0.3, 0.55)


def lift():
    """The platform that stopped at the floor's level, on the drum of the wheel's own axle."""
    global G
    G = 'winda'
    x = -12.25
    cyl('drewno', (x - 1.5, 0, WZ), 1.55, 3.0, 10, None, (0, math.pi / 2, 0))
    for dx in (-1.55, 1.25):
        cyl('metal', (x + dx, 0, WZ), 1.85, 0.3, 10, None, (0, math.pi / 2, 0))
    for k in range(4):
        cyl('lancuch', (x - 1.1 + k * 0.65, 0, WZ), 1.72, 0.32, 8, None, (0, math.pi / 2, 0))
    with place((x, 0, 0.75), rx=0.13, ry=0.05):
        for k in range(8):
            if k == 5:
                continue
            box('deski' if k % 3 else 'stare', (0, -3.6 + k * 1.03, 0), (3.6, 0.95, 0.3), (0, 0, R.uniform(-0.03, 0.03)))
        for sx in (-1, 1):
            box('belki', (sx * 1.5, 0, -0.4), (0.5, 8.2, 0.5))
            box('metal', (sx * 1.75, 0, 0.05), (0.15, 8.3, 0.45))
        crate((-0.5, 2.4, 1.15), 2.0, 0.3)
    for sy in (-1, 1):
        for sx in (-1, 1):
            z = 0.9 + sy * 3.5 * 0.13
            chain((x + sx * 1.4, sy * 3.5, z), (x + sx * 1.0, sy * 1.35, WZ), 0.42, 0.8)
    # the bearing: a squat A-trestle at the hall's edge of the pit
    bx = -9.95
    for sy in (-1, 1):
        beam('drewno', (bx, sy * 3.4, 0), (bx, sy * 0.7, WZ + 0.4), 1.0, 0.8)
        box('metal', (bx, sy * 3.2, 0.35), (1.0, 1.3, 0.5))
    beam('belki', (bx, -2.6, 1.6), (bx, 2.6, 1.6), 0.7, 0.7)
    box('belki', (bx, 0, WZ - 0.2), (0.9, 2.6, 2.4))
    box('metal', (bx, 0, WZ), (1.0, 2.7, 0.5))
    cyl('metal', (bx - 0.2, 0, WZ), 0.95, 0.8, 8, None, (0, math.pi / 2, 0))


def big_wheel():
    global G
    G = 'kolo'
    rr = random.Random(3)
    turn = 0.11

    def rp(a, r, x):
        return (WX + x, r * math.cos(a), WZ + r * math.sin(a))

    n = 28
    for sx in (-1, 1):
        for i in range(n):
            a0, a1 = turn + 2 * math.pi * i / n, turn + 2 * math.pi * (i + 1) / n - 0.012
            j = rr.uniform(-0.12, 0.12)
            hull('drewno' if (i + sx) % 3 else 'belki',
                 [rp(a, r / math.cos(math.pi / n), sx * 1.55 + dx) for a in (a0, a1) for r in (WR - 2.0 + j, WR - 0.35)
                  for dx in (-0.42, 0.42)])
        for i in range(0, n, 2):       # iron straps over the joints
            a = turn + 2 * math.pi * i / n
            hull('metal', [rp(a + da, r, sx * 2.03 + dx) for da in (-0.045, 0.045) for r in (WR - 1.9, WR - 0.45)
                           for dx in (-0.1, 0.1)])
        m = 14
        for i in range(m):             # the inner ring
            a0, a1 = turn + 2 * math.pi * i / m, turn + 2 * math.pi * (i + 1) / m
            hull('belki', [rp(a, r, sx * 1.5 + dx) for a in (a0, a1) for r in (6.9, 8.0) for dx in (-0.3, 0.3)])
        for i in range(12):
            a = turn + 2 * math.pi * (i + 0.5) / 12
            if i == 3 and sx > 0:      # one spoke snapped, its stump torn
                beam('drewno', rp(a, 1.6, sx * 1.5), rp(a, 5.6, sx * 1.5), 0.85, 0.85)
                v = Vector(rp(a, 6, 0)) - Vector(rp(a, 5, 0))
                splinter(rp(a, 5.6, sx * 1.5), v, 0.35, 1.7, 8)
                beam('drewno', rp(a - 0.05, 9.4, sx * 1.5), rp(a, WR - 1.8, sx * 1.5), 0.85, 0.85)
                splinter(rp(a - 0.05, 9.4, sx * 1.5), -v, 0.35, 1.4, 9)
                continue
            beam('drewno' if i % 2 else 'deski', rp(a, 1.6, sx * 1.5), rp(a, WR - 1.8, sx * 1.5), 0.85, 0.85)
        # a pale patch bolted over a cracked felloe
        a = turn + 1.18 if sx > 0 else 2.5
        hull('lata', [rp(a + da, r, sx * 2.1 + dx) for da in (-0.17, 0.17) for r in (WR - 1.75, WR - 0.6) for dx in (-0.14, 0.14)])
    for i in range(n):                 # the drum's staves between the two rims
        if i in (4, 5, 11, 19):
            continue
        a = turn + 2 * math.pi * (i + 0.5) / n
        c = rp(a, WR - 1.0, 0)
        box('deski' if i % 4 else 'stare', c, (2.4, 2.6, 0.35), (a - math.pi / 2, 0, 0))
    # hub, axle, iron
    cyl('belki', (WX - 2.4, 0, WZ), 2.3, 4.8, 12, None, (0, math.pi / 2, 0))
    for dx in (-2.5, 2.2):
        cyl('metal', (WX + dx, 0, WZ), 2.5, 0.35, 12, None, (0, math.pi / 2, 0))
    cyl('drewno', (-21.6, 0, WZ), 0.95, 12.0, 8, None, (0, math.pi / 2, 0))
    rock('skala', (-22.6, 0, 2.6), (1.6, 3.4, 3.6), 21, 12)
    box('belki', (-21.0, 0, WZ - 1.3), (1.0, 4.2, 1.1))
    # the great chain: over the rim's groove and down both sides into the glow
    m = 34
    pts = [Vector(rp(math.pi * k / m, WR + 0.05, 0)) for k in range(m + 1)]
    for k in range(m):
        q = (pts[k + 1] - pts[k]).to_track_quat('Z', 'X').to_matrix().to_4x4()
        w, t = (1.25, 0.42) if k % 2 else (0.42, 1.1)
        hull('lancuch', [(sa * w / 2, sb * t / 2, sc * 0.86) for sa in (-1, 1) for sb in (-1, 1) for sc in (-1, 1)],
             Matrix.Translation((pts[k] + pts[k + 1]) / 2) @ q)
    for sy in (-1, 1):
        chain((WX, sy * (WR + 0.05), WZ), (WX, sy * (WR + 0.05), SHAFT_Z + 0.5), 1.25, 1.45)
    for y in (-6.0, 6.5):              # two slack chains from the hub
        chain((WX + 1.0, y * 0.33, WZ - 1.5), (WX + 0.6, y, SHAFT_Z + 0.6), 0.6, 1.5)


# ---------------------------------------------------------------- tracks: incline, bridge, floor lines
A0, A1, INC_R = -62.0, 48.0, 18.5
TOP = 12.0


def inc_z(deg):
    return 0.35 + (TOP - 0.35) * max(0, min(1, (deg - A0) / (A1 - A0)))


def track_pts():
    out = [pol(A0 + (A1 - A0) * i / 14, INC_R, inc_z(A0 + (A1 - A0) * i / 14)) for i in range(15)]
    return out + [Vector((10.2, 15.2, TOP)), Vector((7.4, 16.1, TOP)), Vector((4.6, 16.2, TOP)), Vector((1.6, 16.2, TOP))]


WEST = [Vector((-5.4, 16.2, TOP - 0.15)), Vector((-9.0, 16.2, TOP)), Vector((-13.6, 16.2, TOP))]
DECK_W = 5.2


def deck(P, seed, skip=(), torn_start=False, torn_end=False):
    rr = random.Random(seed)
    L = [0.0]
    for a, b_ in zip(P, P[1:]):
        L.append(L[-1] + (b_ - a).length)

    def at(s):
        for i in range(len(P) - 1):
            if s <= L[i + 1] or i == len(P) - 2:
                t = (s - L[i]) / (L[i + 1] - L[i])
                return P[i].lerp(P[i + 1], t), (P[i + 1] - P[i]).normalized()

    n = int(L[-1] / 1.32)
    for k in range(n):
        if k in skip:
            continue
        c, d = at((k + 0.5) * L[-1] / n)
        w = DECK_W + rr.uniform(-0.2, 0.5)
        end = (torn_end and k >= n - 3) or (torn_start and k < 3)
        off = 0.0
        if end:
            w *= rr.uniform(0.45, 0.8)
            off = rr.uniform(-1, 1)
        nrm = Vector((-d.y, d.x, 0)).normalized()
        box(('deski', 'stare', 'deski', 'drewno', 'lata')[rr.choice((0, 0, 1, 1, 2, 3, 3, 4))], c + nrm * off - Vector((0, 0, 0.15)),
            (1.16, w, 0.28), (0, -math.asin(d.z), math.atan2(d.y, d.x) + rr.uniform(-0.05, 0.05)))
    for sd in (-1, 1):
        for i in range(len(P) - 1):
            t0 = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
            t1 = P[min(i + 2, len(P) - 1)] - P[i]
            n0 = Vector((-t0.y, t0.x, 0)).normalized()
            n1 = Vector((-t1.y, t1.x, 0)).normalized()
            beam('belki', P[i] + n0 * sd * 1.9 - Vector((0, 0, 0.75)), P[i + 1] + n1 * sd * 1.9 - Vector((0, 0, 0.75)), 0.85, 0.6)
    rails(P, 3.3, 0.18, 0, 0.26)


def bent(c, deg, z, seed, patched=False):
    """A trestle bent under the deck: two battered posts, a cap, a sill and one diagonal."""
    with place((c[0], c[1], 0), rz=math.radians(deg)):   # local x across the track
        top = z - 1.2
        for sx in (-1, 1):
            beam('drewno', (sx * 2.7, 0, 0), (sx * 1.95, 0, top), 0.85, 0.85)
            rock('kamien2', (sx * 2.75, 0, 0.1), (0.9, 0.9, 0.5), seed * 3 + sx + 1, 8)
        box('belki', (0, 0, top - 0.05), (5.6, 0.95, 0.7))
        if z > 4.5:
            s = 1 if seed % 2 else -1
            beam('stare', (-2.5 * s, 0.5, 0.9), (2.1 * s, 0.5, top - 0.6), 0.3, 0.6)
        if patched:
            box('lata', (2.35, -0.5, top * 0.5), (0.7, 0.35, 3.2), (0, -0.09, 0))
            for dz in (-1.1, 1.1):
                box('metal', (2.35, -0.05, top * 0.5 + dz), (1.15, 1.3, 0.25))


def tracks():
    global G
    G = 'pochylnia'
    P = track_pts()
    deck(P, 5, skip=(11, 19, 20, 33), torn_end=True)
    for k, a in enumerate((-41, -23, -6, 11)):
        bent(pol(a, INC_R), a, inc_z(a), 100 + k, patched=k in (1, 3))
    # the low end rests on crib blocks
    for a, h in ((-55, 0.45),):
        c = pol(a, INC_R)
        box('belki', (c.x, c.y, h / 2), (5.4, 1.2, h), (0, 0, math.radians(a)))
    # posts and a rope along the open side of the incline's high part
    prev = None
    for a in (0, 12, 24, 36, 47):
        p = pol(a, INC_R - 2.75, inc_z(a) - 0.6)
        box('belki', (p.x, p.y, p.z + 1.9), (0.42, 0.42, 3.8), (0, 0, math.radians(a)))
        q = p + Vector((0, 0, 3.5))
        if prev:
            mid = (prev + q) / 2 - Vector((0, 0, 0.45))
            beam('lina', prev, mid, 0.2)
            beam('lina', mid, q, 0.2)
        prev = q
    G = 'most'
    deck(WEST, 9, skip=(4,), torn_start=True)
    bent((8.7, 16.1), 90, TOP, 110)
    bent((-10.9, 16.2), 90, TOP, 112, patched=True)
    # struts carrying the broken spans, torn stringers
    for sy in (-1, 1):
        beam('drewno', (8.5, 16.2 + sy * 2.3, 6.6), (3.4, 16.2 + sy * 1.9, TOP - 1.1), 0.6, 0.6)
        beam('drewno', (-10.7, 16.2 + sy * 2.3, 6.8), (-6.6, 16.2 + sy * 1.9, TOP - 1.2), 0.6, 0.6)
        splinter((1.6, 16.2 + sy * 1.9, TOP - 0.75), (-1, 0, -0.1), 0.3, 1.8, 50 + sy)
        splinter((-5.4, 16.2 + sy * 1.9, TOP - 0.9), (1, 0, -0.15), 0.3, 1.7, 53 + sy)
    # one rail still spans the gap, bent; the other curls down
    a = [(1.6, 14.55, TOP + 0.18), (-0.6, 14.5, TOP - 0.7), (-3.2, 14.6, TOP - 0.75), (-5.4, 14.55, TOP + 0.05)]
    for p, q in zip(a, a[1:]):
        beam('szyna', p, q, 0.35, 0.28)
    a = [(1.6, 17.85, TOP + 0.18), (0.4, 17.9, TOP - 0.2), (-0.4, 18.1, TOP - 1.3), (-0.6, 18.3, TOP - 2.6)]
    for p, q in zip(a, a[1:]):
        beam('szyna', p, q, 0.35, 0.28)
    # loose planks on the bent rail
    box('stare', (-1.0, 14.7, TOP - 0.3), (0.9, 3.0, 0.25), (0.25, 0.1, 0.2))
    # hand posts and ropes on the bridge
    for sy, xs in ((13.35, (8.4, 5.2, 2.2)), (19.0, (8.4, 5.2, 2.2)), (13.35, (-6.4, -9.6)), (19.0, (-6.4, -9.8, -12.6))):
        prev = None
        for x in xs:
            box('belki', (x, sy, TOP + 1.2), (0.42, 0.42, 4.2), (0, 0.04 * (x % 3 - 1), 0))
            q = Vector((x, sy, TOP + 3.0))
            if prev:
                mid = (prev + q) / 2 - Vector((0, 0, 0.5))
                beam('lina', prev, mid, 0.2)
                beam('lina', mid, q, 0.2)
            prev = q
    # the west end stands on the rock: a beam under the deck's end
    box('belki', (-13.9, 16.2, TOP - 0.9), (0.9, 5.4, 0.9))
    beam('drewno', (-16.6, 16.2, TOP - 4.6), (-13.6, 16.2, TOP - 1.2), 0.7, 0.7)
    G = 'tory'
    # the main line through the hall (the way's own bend) and the branch that climbs the incline
    rails([(-2.9, -24.4, 0), (-1.5, -12, 0), (0, 0, 0), (-0.8, 12, 0), (-1.6, 24.4, 0)], 4.4, 0.24, 3.0)
    f = pol(A0, INC_R)
    rails([(-2.8, -23.6, 0), (0.6, -21.6, 0), (4.6, -19.0, 0), (f.x, f.y, 0.3)], 3.3, 0.24, 2.4, 0.26)
    # a switch lever at the fork
    box('belki', (5.6, -21.7, 0.4), (1.4, 1.0, 0.8), (0, 0, 0.5))
    beam('metal', (5.6, -21.7, 0.7), (6.5, -21.2, 3.4), 0.22)
    blob('znak', (6.55, -21.17, 3.5), (0.35, 0.35, 0.35), 3, 8)


def gallery():
    """The third level: a wall gallery with rails at 17.6 over the incline's top, broken off by the north portal."""
    global G
    G = 'galeria'
    z, r = 17.6, 20.9
    P = [pol(a, r, z - (0.35 if a > 64 else 0)) for a in (24, 32, 40, 48, 56, 64, 69)]
    rr = random.Random(33)
    n = 14
    for k in range(n):
        a = 24 + 45 * (k + 0.5) / n
        if k in (5, 11):
            continue
        w = 3.7 + rr.uniform(-0.2, 0.4) - (1.4 if k > 11 else 0)
        box(('deski', 'stare', 'drewno')[k % 3], pol(a, r, z - 0.15 - (0.3 if k > 12 else 0)), (w, 1.05, 0.26), (0.08 * (k > 11), 0, math.radians(a) + rr.uniform(-0.05, 0.05)))
    for dr in (-1.25, 1.25):
        for i in range(len(P) - 1):
            a, b_ = P[i], P[i + 1]
            na, nb = a.normalized(), b_.normalized()
            beam('belki', a + Vector((na.x, na.y, 0)) * dr - Vector((0, 0, 0.6)), b_ + Vector((nb.x, nb.y, 0)) * dr - Vector((0, 0, 0.6)), 0.65, 0.5)
    rails(P, 2.6, 0.18, 0, 0.24)
    for dr in (-1.25, 1.25):
        q = pol(69, r + dr, z - 0.95)
        splinter(q, (-0.95, 0.3, -0.1), 0.25, 1.5, 81)
    for a in (26, 38, 50, 62):         # brackets out of the wall
        beam('belki', pol(a, 23.6, z - 1.15), pol(a, 19.0, z - 1.15), 0.7, 0.7)
        beam('drewno', pol(a, 23.4, z - 5.2), pol(a, 19.6, z - 1.4), 0.6, 0.6)
    # the chute from the gallery's end by the hut down to the incline's top landing
    a, b_ = pol(27, 18.7, z - 0.4), pol(40, 18.0, inc_z(40) + 1.0)
    d = (b_ - a)
    s = Vector((-d.y, d.x, 0)).normalized()
    beam('stare', a, b_, 0.25, 1.7)
    for sg in (-1, 1):
        beam('deski', a + s * sg * 0.9 + Vector((0, 0, 0.4)), b_ + s * sg * 0.9 + Vector((0, 0, 0.4)), 0.85, 0.22)
    # a small tub left on the gallery
    q = pol(50, r, z + 0.05)
    with place(q, rz=math.radians(140)):
        hull('rdza', [(sx * (1.3 if k < 1 else 1.7), sy * (0.9 if k < 1 else 1.25), k) for sx in (-1, 1) for sy in (-1, 1) for k in (0.7, 2.3)])
        box('metal', (0, 0, 0.6), (2.6, 1.5, 0.35))
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl('metal', (sx * 0.85, sy * 1.2 + 0.1, 0.5), 0.45, 0.22, 7, None, (math.pi / 2, 0, 0))
        for k in range(3):
            rock(('ruda', 'miedz', 'ruda')[k], (-0.8 + k * 0.8, 0, 2.4), (0.75, 0.8, 0.5), 480 + k, 7)
        cluster((0.3, 0, 2.6), (0, 0, 1), 2, 0.45, 482)


def footing():
    """Broken rock along the foot of the wall, so that props and terrain meet softly."""
    global G
    G = 'glazy'
    rr = random.Random(44)
    for k, a in enumerate((-60, -44, -30, -9, 9, 24, 45, 53, 66, 122, 146, 156, 166, 194, 204, 216)):
        s = rr.uniform(1.1, 2.0)
        p = pol(a, 23.5, s * 0.25)
        rock(('skala', 'skala2')[k % 2] if a < 40 or a > 170 else ('skala_c', 'skala_c2')[k % 2], p, (s, s, s * rr.uniform(0.9, 1.5)), 660 + k, 10)
        q = pol(a + rr.uniform(3, 5), 22.7, 0.2)
        if -70 < a < 66:
            rock('kamien2' if k % 3 else 'skala2', q, (0.8, 0.7, 0.6), 680 + k, 8)


def train():
    global G
    G = 'wozki'
    # the cart hanging over the bridge's gap, nose down, off its rails on the north side
    cart((-6.3, 16.9, TOP - 0.45), (0.05, 0.42, 0.10), True, 1)
    # the runaway train at the incline's foot
    cart((10.0, -11.5, 0.05), (0.07, 0.05, 1.32), True, 2, 3)
    cart((12.6, -5.6, 2.3), (1.75, 0.05, 1.05), False, 3)
    cart((14.2, 0.6, 0.35), (0.38, -0.1, 1.72), True, 4)
    for a, b_ in (((10.7, -8.6, 1.3), (11.6, -7.4, 0.8)),):
        chain(a, b_, 0.4, 0.7)
    rr = random.Random(6)
    for k in range(15):                # spilled ore
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.5, 2.6)
        rock(('ruda', 'miedz', 'skala2', 'ruda', 'miedz2')[k % 5], (10.9 + d * math.cos(a), -5.8 + d * 1.2 * math.sin(a), 0.2),
             (0.6, 0.5, 0.45), 160 + k, 7)
    cluster((10.6, -5.0, 0.2), (0, 0, 1), 3, 0.55, 5)
    cyl('metal', (7.0, -8.6, 0.0), 0.75, 0.3, 8, None, (0.15, 0, 0))   # a lost wheel
    # an upright cart waiting under the crusher's spout
    cart((11.4, 12.7, 0), (0, 0, -0.75), True, 7)


# ---------------------------------------------------------------- crusher, hut
def crusher():
    global G
    G = 'kruszarka'
    with place((16.7, 11.2, 0), rz=face_in(34)):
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
            for k in range(8):
                a = tn + k * math.pi / 4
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
    A, F, W, D, H = -38.0, 11.0, 7.4, 6.6, 5.5
    with place(pol(A, 18.25), rz=face_in(A)):
        # stilts: the inner pair splinted where a cart hit it
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('drewno', (sx * 3.2, sy * 3.0, (F - 0.8) / 2), (0.95, 0.95, F - 0.8))
                rock('kamien2', (sx * 3.2, sy * 3.0, 0.15), (1.0, 1.0, 0.6), 230 + sx + 3 * sy, 8)
            beam('belki', (sx * 3.2, -3.3, F - 1.2), (sx * 3.2, 3.3, F - 1.2), 0.8, 0.7)
            beam('stare', (sx * 3.2 + 0.5, -2.9 * sx, 5.2), (sx * 3.2 + 0.5, 2.9 * sx, F - 1.6), 0.3, 0.55)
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
        for sy in (-0.75, 0.75):
            beam('drewno', (-6.7, 0.9 + sy, F + 2.4), (-7.6, 0.9 + sy, 4.9), 0.3, 0.35)
        for k in range(6):
            t = k / 6
            box('stare', (lerp(-7.55, -6.9, t), 0.9, lerp(5.5, 11.0, t)), (0.25, 1.5, 0.25))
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


def portal(deg, seed, r=21.7):
    """The timber set where the passage opens into the hall: 20.4 clear, 17 high."""
    with place(pol(deg, r), rz=face_in(deg)):
        for sx in (-1, 1):
            patched_post(sx * 10.0, 0, 17.0, 1.35, seed + sx, True)
            beam('belki', (sx * 9.6, 0, 12.6), (sx * 6.2, 0, 16.9), 0.8, 0.8)
            rock('kamien2', (sx * 10.2, -0.1, 0.2), (1.4, 1.4, 0.8), seed + 9 + sx, 9)
        box('drewno', (0, 0, 17.7), (22.6, 1.6, 1.5))
        box('belki', (0, 0.2, 19.0), (20.0, 1.2, 1.0))
        # lagging boards over the cap
        for k in range(4):
            for j in range(2):
                if (k, j) == (2, 1):
                    continue
                box(('stare', 'drewno', 'belki')[(k + 2 * j) % 3], (-7.2 + k * 4.8 + 0.8 * j, 0.7 + 0.3 * j, 19.9 + j * 1.15),
                    (4.7 - j, 0.4, 1.05), (0.08, 0.02 * (k % 3 - 1), 0))


def frames():
    global G
    G = 'stemple'
    portal(DS, 300)
    portal(DN, 320)
    # one cap has cracked: a splint of pale boards and iron
    with place(pol(DS, 20.75), rz=face_in(DS)):
        box('lata', (2.6, 0, 17.6), (6.0, 0.35, 0.9), (0, 0.05, 0))
        for x in (0.4, 4.8):
            box('metal', (x, 0.45, 17.65), (0.35, 1.9, 2.0))
    # props along the walls and the roof's spokes to a ring
    ring_r, ring_z = 6.6, 22.55
    for k, a in enumerate((-64, -14, 21, 60, 150, 180, 210, 232)):
        p = pol(a, 22.7)
        west = 140 < a < 220
        patched_post(p.x, p.y, 20.4, 1.15, 340 + k, k in (1, 3, 5))
        top = pol(a, 22.2, 20.7)
        end = pol(a, ring_r, ring_z)
        if a == 232:                    # broken by the cave-in: the stub, torn
            q = top.lerp(end, 0.33)
            beam('drewno', top, q, 1.05, 1.05)
            splinter(q, end - top, 0.45, 2.2, 61, n=5)
            beam('drewno', top.lerp(end, 0.62) - Vector((0, 0, 1.2)), end, 1.05, 1.05)
            splinter(top.lerp(end, 0.62) - Vector((0, 0, 1.2)), top - end, 0.45, 1.9, 62, n=4)
            continue
        beam('drewno' if k % 2 else 'belki', top, end, 1.05, 1.05)
        if not west:
            beam('belki', pol(a, 22.3, 16.6), pol(a, 18.4, 21.0), 0.6, 0.6)
    for k in range(10):
        a0, a1 = 36 * k, 36 * (k + 1)
        beam('belki', pol(a0, ring_r, ring_z + 0.2), pol(a1, ring_r, ring_z + 0.2), 1.0, 1.2)
        cyl('metal', pol(a0, ring_r, ring_z - 0.5), 0.75, 0.35, 6)
    # lanterns on the portals
    for deg in (DS, DN):
        for sx in (-1, 1):
            with place(pol(deg, 21.7), rz=face_in(deg)):
                box('belki', (sx * 9.75, -1.35, 8.0), (0.8, 1.6, 0.35))
                lamp((sx * 9.75, -1.6, 9.05), 1.1, 330 if deg == DS else 260)
    p = pol(180, 21.0)
    box('belki', (-21.4, 0.0, 14.2), (1.6, 0.8, 0.35))
    lamp((-20.75, 0, 15.2), 1.0, 220)
    p = pol(-14, 21.3)
    box('belki', (p.x, p.y, 13.0), (1.6, 0.8, 0.35), (0, 0, math.radians(-14)))
    lamp((p.x - 0.4, p.y, 14.0), 1.0, 260)
    p = pol(60, 21.4)
    box('belki', (p.x, p.y, 13.9), (1.6, 0.8, 0.35), (0, 0, math.radians(60)))
    lamp((p.x - 0.2, p.y - 0.5, 14.9), 1.0, 230)


def vein(deg, z0, z1, slope, seed, w=1.6, cr=5, r=23.2):
    """A band of ore in the wall: broken dark rock, copper and green ore lumps, blue crystals growing inward."""
    rr = random.Random(seed)
    n = max(3, int((z1 - z0) / 1.7))
    for i in range(n):
        t = (i + 0.5) / n
        a = deg + slope * (t - 0.5) + rr.uniform(-1.5, 1.5)
        p = pol(a, r, lerp(z0, z1, t))
        rock('skala2' if i % 2 else 'skala', p, (w * 1.25, w * 1.25, 1.5), seed * 5 + i, 9)
        for k in range(3):
            q = pol(a + rr.uniform(-3.6, 3.6), r - w * rr.uniform(0.75, 1.0), p.z + rr.uniform(-0.8, 0.8))
            rock(('miedz', 'miedz', 'miedz2')[k], q, (0.75, 0.7, 0.6), seed * 13 + i * 3 + k, 7)
    for k in range(cr):
        t = (k + 0.5) / cr
        a = deg + slope * (t - 0.5)
        cluster(pol(a, r - w * 0.8, lerp(z0, z1, t)), -pol(a, 1), 3, rr.uniform(0.7, 1.05), seed + 70 + k)
    c = pol(deg, r - w - 1.6, (z0 + z1) / 2)
    LIGHTS.append((tuple(c), 110, (0.3, 0.55, 1.0)))


def veins():
    global G
    G = 'zyly'
    vein(4, 10.5, 19.5, 26, 401, 1.5, 5)
    vein(164, 5.0, 20.0, -14, 402, 1.6, 6, 22.9)
    vein(197, 3.0, 19.0, 16, 403, 1.6, 6, 22.9)
    vein(76, 19.6, 22.6, 10, 404, 1.2, 2, 22.9)
    vein(-52, 2.0, 9.5, 12, 405, 1.3, 3)
    vein(128, 13.5, 21.0, 10, 406, 1.5, 4)


def story():
    global G
    G = 'slady'
    # the bench by the shaft's fence: six helmets set down in a row, seven picks leaning beneath, one lantern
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
    with place((-13.0, -18.1, 0), rz=math.radians(36), rx=-0.1):
        hull('skala', [(-2.6, 0.4, -0.3), (2.5, 0.4, -0.3), (2.3, 0.4, 6.4), (-1.9, 0.4, 7.3), (-2.4, -0.4, -0.3), (2.4, -0.4, -0.3),
                       (2.1, -0.35, 6.1), (-1.7, -0.35, 6.9), (0, -0.35, 7.3), (-2.9, 1.6, -0.3), (2.9, 1.6, -0.3), (0, 1.5, 7.2)])
        for row in range(4):
            for g in range(3 if row < 3 else 1):
                bx = -1.75 + g * 1.28
                z = 5.7 - row * 1.15
                for s in range(4 if row < 3 else 3):
                    box('kreda', (bx + s * 0.24, -0.42 + 0.004 * row, z + 0.03 * (s % 2)), (0.09, 0.08, 0.78), (0, 0.05 * (s % 3 - 1), 0))
                if row < 3:
                    beam('kreda', (bx - 0.14, -0.44, z - 0.32), (bx + 0.86, -0.44, z + 0.3), 0.08, 0.1)
    # the boarded-up side tunnel with its warning
    with place(pol(128, 22.9), rz=face_in(128)):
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
    for k, (a, r) in enumerate(((-20, 21.0), (-15, 19.6), (0, 21.4), (3, 19.9))):
        p = pol(a, r)
        sack((p.x, p.y, 0), 1.0, (0, 0, k), 370 + k)
    p = pol(15, 21.0)
    crate((p.x, p.y, 1.25), 2.5, 0.4)
    crate((p.x - 0.2, p.y + 0.3, 3.45), 1.9, 0.9)
    p = pol(57, 19.2)
    barrel((p.x, p.y, 0), 2.9, 1.1)
    p = pol(63, 21.2)
    barrel((p.x, p.y, 0), 2.9, 1.1)


def cavein():
    global G
    G = 'zawal'
    rr = random.Random(12)
    # the fall: big slabs into the shaft's south end, jamming the wheel, and against the wall
    for k, (x, y, z, s) in enumerate(((-17.4, -16.6, 1.6, 3.2), (-19.6, -13.6, 1.2, 2.5), (-15.4, -18.2, 3.2, 2.4),
                                      (-18.3, -15.0, 5.0, 2.3), (-16.2, -17.4, 7.2, 1.9), (-20.2, -11.2, 3.6, 1.7),
                                      (-19.9, -12.4, 6.9, 1.5), (-13.9, -17.0, 0.4, 1.5))):
        rock('skala' if k % 2 else 'skala2', (x, y, z), (s * 0.95, s * 0.8, s * 0.95), 420 + k, 11)
    # the torn chimney: jagged rocks round a hole of pale daylight
    c = Vector((-13.2, -14.6, 22.9))
    poly('swit', [(c.x + 2.6 * math.cos(-k * 1.0472), c.y + 2.6 * math.sin(-k * 1.0472), 23.55) for k in range(6)])
    for k in range(10):
        a = k * 0.6283
        r = 3.0 + rr.uniform(-0.2, 0.5)
        rock('skala' if k % 2 else 'skala2', (c.x + r * math.cos(a), c.y + r * math.sin(a), 22.9), (1.3, 1.1, rr.uniform(0.9, 1.7)), 440 + k, 9)
    for k in range(4):                  # roots that came down with it
        a = 1.2 + k * 1.3
        p = c + Vector((2.3 * math.cos(a), 2.3 * math.sin(a), 0))
        q = p + Vector((rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), -rr.uniform(2.5, 4.5)))
        limb('korzen', p, q, 0.26, 0.14, 4)
        limb('korzen', q, q + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), -rr.uniform(1.2, 2.6))), 0.14, 0.0, 4)
    for k in range(9):
        rock('skala2', (rr.uniform(-13.5, -10.6), rr.uniform(-20, -17.2), 0.2), (0.6, 0.5, 0.5), 460 + k, 7)
    LIGHTS.append(((-12.4, -13.4, 15.5), 420, (0.62, 0.78, 1.0)))


def fern(c, s, seed):
    rr = random.Random(seed)
    n = 7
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
    # mossy buttress rocks either side of the south portal
    for k, (a, r, s) in enumerate(((-67, 22.8, 2.0), (-69, 22.0, 1.3), (-60, 23.0, 1.6))):
        p = pol(a, r)
        rock('skala', (p.x, p.y, 0.8), (s, s, s * 1.2), 500 + k, 10)
        rock('mech', (p.x, p.y, 0.8 + s * 0.75), (s * 0.85, s * 0.85, s * 0.5), 510 + k, 9)
    for k, (x, y, s) in enumerate(((7.6, -21.2, 0.9), (10.4, -19.6, 1.05), (12.4, -18.4, 0.8), (15.2, -16.0, 1.0), (-11.0, -20.6, 0.95),
                                   (-9.9, -18.9, 0.7), (17.4, -13.9, 0.85), (12.4, -12.7, 0.7), (9.2, -21.6, 1.1), (13.6, -17.6, 1.1), (-12.2, -20.2, 1.0), (7.9, -19.8, 0.7), (19.5, -11.0, 0.8), (-10.6, -21.6, 1.2), (-15.2, -16.3, 0.7))):
        fern((x, y, 0.05 if k < 14 else 5.0), s, 520 + k)
    # roots feeling their way down over the portal and the wall
    with place(pol(DS, 20.9), rz=face_in(DS)):
        for k in range(11):
            x = -9.4 + k * 1.9 + rr.uniform(-0.5, 0.5)
            L = rr.uniform(1.8, 5.2) if abs(x) > 4 else rr.uniform(1.0, 2.6)
            p = Vector((x, 0.2, 19.2))
            for j in range(3):
                q = p + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.3, 0.2), -L / 3 - 0.4))
                limb('korzen', p, q, 0.24 - 0.07 * j, 0.17 - 0.07 * j if j < 2 else 0.0, 4)
                p = q
            if k % 2:
                blob('mech2', (x, 0.1, 19.4), (1.2, 0.7, 0.5), 540 + k, 8)
    for k, (a, z) in enumerate(((-70, 6.0), (-56, 15.0), (-124, 9.0), (-122, 14.0), (-60, 5.0), (-45, 20.5), (-125, 18.5))):
        p = pol(a, 23.6, z)
        blob('mech' if k % 2 else 'mech2', p, (1.5, 1.5, 1.3), 580 + k, 10)
        for j in range(3):             # moss hanging in tongues
            q = p * 1.0 - pol(a, 1.1) + Vector((rr.uniform(-0.7, 0.7), rr.uniform(-0.7, 0.7), 0))
            limb('mech2' if k % 2 else 'mech', q, q - Vector((0, 0, rr.uniform(1.5, 3.2))), 0.4, 0.0, 4)
    for k, a in enumerate((-66, -57, -47, -34)):
        p = pol(a, 23.0, 20.5)
        for j in range(4):
            q = p + Vector((rr.uniform(-0.9, 0.9), rr.uniform(-0.6, 0.6), -rr.uniform(2.4, 3.6)))
            limb('korzen', p, q, 0.42 - 0.1 * j, 0.32 - 0.1 * j if j < 3 else 0.0, 5)
            p = q
    for k, (x, y, r) in enumerate(((3.6, -14.8, 1.9), (-8.0, -14.2, 1.5), (7.0, -18.9, 1.2))):
        flat_patch('mech2', (x + 0.3, y - 0.2), r * 1.3, 0.05, 550 + k)
        flat_patch('woda', (x, y), r, 0.08, 555 + k)
    for k in range(9):
        a, r = rr.choice((-66, -56, -48, -44)) + rr.uniform(-3, 3), rr.uniform(20.6, 22.2)
        p = pol(a, r)
        h = rr.uniform(0.4, 0.9)
        cyl('grzyb', (p.x, p.y, 0), 0.1, h, 5)
        cyl('grzyb', (p.x, p.y, h), 0.38, 0.28, 6, 0.08)


def ashen_side():
    global G
    G = 'popioly'
    rr = random.Random(17)
    # warm rock swelling out beside the north portal
    for k, (a, r, z, s) in enumerate(((64, 23.0, 1.4, 2.6), (59, 23.6, 5.0, 2.2), (66, 23.4, 6.4, 2.3), (62, 23.8, 10.5, 2.0),
                                      (121, 23.8, 2.0, 1.6), (119, 24.0, 11.0, 2.0), (66, 23.8, 14.5, 1.8))):
        rock('skala_c' if k % 2 else 'skala_c2', pol(a, r, z), (s * 0.8, s * 0.8, s * 1.4), 600 + k, 11)
        if k in (0, 2):
            p = pol(a, r - s * 0.78, z)
            for j in range(3):
                beam('zar2', p + Vector((0.22 * (j % 2) - 0.3, 0.25, -1.4 + j * 0.8)), p + Vector((0.22 * ((j + 1) % 2) - 0.3, 0.2, -0.6 + j * 0.8)), 0.08, 0.08)
    # dry floor: cracked plates over a dull ember
    for cx, cy, rx, ry, sd in ((5.4, 20.6, 3.4, 2.4, 1), (-8.0, 20.4, 3.2, 2.2, 2), (-4.8, 10.4, 2.6, 1.9, 3), (4.8, 11.8, 2.5, 1.8, 4)):
        flat_patch('zar2', (cx, cy), rx * 0.92, 0.03, 620 + sd, ry / rx)
        LIGHTS.append(((cx, cy, 1.2), 20, (1.0, 0.36, 0.1)))
        for i in range(-2, 3):
            for j in range(-2, 3):
                u, v = (i + rr.uniform(-0.2, 0.2)) / 2.3, (j + rr.uniform(-0.2, 0.2)) / 2.3
                if u * u + v * v > 1.0:
                    continue
                x, y = cx + u * rx, cy + v * ry
                w, d = rx / 2.6, ry / 2.6
                hull('skala_c' if (i + j) % 2 else 'skala_c2',
                     [(x + sa * w * rr.uniform(0.6, 0.9), y + sb * d * rr.uniform(0.6, 0.9), z) for sa in (-1, 1) for sb in (-1, 1)
                      for z in (0.02, rr.uniform(0.08, 0.16))])
    for k, (a, r) in enumerate(((61, 20.8), (117, 21.6), (70, 21.6))):
        p = pol(a, r)
        blob('popiol', (p.x, p.y, 0.0), (2.0, 1.5, 0.5), 640 + k, 12)


# ---------------------------------------------------------------- render-only context: the rock shell, passages, people
def shell_group(name):
    global G
    G = 'ctx_' + name


def context_scene():
    """The hall as World/TunnelWriter carves it (r 24, h 24, two 20 x 18 passages), a little rough like terrain."""
    rr = random.Random(9)
    ha = math.degrees(math.asin(10 / HR))
    spans = [(DS + ha, DN - ha, 22, False), (DN - ha, DN + ha, 7, True), (DN + ha, DS + 360 - ha, 19, False), (DS - ha, DS + ha, 7, True)]
    ang = []
    door = []
    for a0, a1, n, d in spans:
        for i in range(n):
            ang.append(a0 + (a1 - a0) * i / n)
            door.append(d)
    n = len(ang)
    zs = [-0.5, 3, 6, 9, 12, 15, 18, 21, 24.4]
    edge = {i for i in range(n) if door[i] or door[i - 1]}
    grid = [[None] * len(zs) for _ in range(n)]
    for i in range(n):
        for j, z in enumerate(zs):
            r = HR + 0.35 + (0 if i in edge and z <= 18 else rr.uniform(0, 1.5)) - (1.6 if j == len(zs) - 1 else 0)
            zz = z + (0 if j == 0 or z == 18 else rr.uniform(-0.6, 0.6)) + (0.6 if j == len(zs) - 1 else 0)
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
                facing(m, tri, (0, 0, 10))
    shell_group('roof')
    prev = [grid[i][-1] for i in range(n)]
    for r in (15, 7.5):
        cur = [pol(ang[i], r, 24.6 + rr.uniform(-0.3, 1.2)) for i in range(n)]
        for i in range(n):
            k = (i + 1) % n
            m = rr.choice(('c_skala', 'c_skala2', 'c_skala3'))
            facing(m, (prev[i], prev[k], cur[k]), (0, 0, 10))
            facing(m, (prev[i], cur[k], cur[i]), (0, 0, 10))
        prev = cur
    for i in range(n):
        facing('c_skala2', (prev[i], prev[(i + 1) % n], (0, 0, 25.2)), (0, 0, 10))
    for k in range(22):
        q = pol(rr.uniform(0, 360), rr.uniform(0, 13), 26.0)
        rock(('c_skala', 'c_skala2', 'c_skala3')[k % 3], q, (rr.uniform(3, 5), rr.uniform(2.5, 4), rr.uniform(1.4, 2.4)), 800 + k, 12)
    # floor with the shaft left open
    shell_group('floor')
    xs, ys = [-60, -21, -14.5, -10.6, 60], [-90, -16, -4.5, 4.5, 16, 90]
    for i in range(4):
        for j in range(5):
            if (i == 1 and 0 < j < 4) or (i == 2 and j == 2):
                continue
            poly('c_ziemia', [(xs[i], ys[j], 0), (xs[i + 1], ys[j], 0), (xs[i + 1], ys[j + 1], 0), (xs[i], ys[j + 1], 0)])
    for k in range(26):
        x, y = rr.uniform(-9, 14), rr.uniform(-24, 24)
        if x < -8 and abs(y) < 7:
            continue
        flat_patch('c_ziemia2' if y < 4 else 'c_ziemia3', (x, y), rr.uniform(1.2, 2.6), 0.012 + 0.0004 * k, 700 + k)
    # the two passages with the generator's timber sets, rails and lanterns
    for tag, p0, p1 in (('s', (-2.83, -23.6), (-8.2, -64)), ('n', (-1.6, 24.2), (-4.6, 70))):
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
    for fx, fy, frz in FIGS:
        with place((fx, fy, 0), rz=frz):
            for sx in (-1, 1):
                box('c_man', (sx * 0.4, 0, 1.0), (0.65, 0.65, 2.0))
                box('c_man', (sx * 1.0, 0, 2.95), (0.5, 0.6, 2.0))
            box('c_man', (0, 0, 3.0), (1.4, 0.75, 2.1))
            box('c_man2', (0, 0, 4.6), (0.9, 0.9, 1.0))


FIGS = [(3.5, -4.0, 0.6), (-3.5, 3.5, 2.2)]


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
    way = [(-2.9, -24.4), (0, 0), (-1.6, 24.4)]
    for o in objs:
        far = top = 0
        block = []
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            if p.z > 0:
                far = max(far, math.hypot(p.x, p.y))
            top = max(top, p.z)
            if 0.45 < p.z < 10.2 and math.hypot(p.x, p.y) < 21:
                a, b_ = (way[0], way[1]) if p.y < 0 else (way[1], way[2])
                x = a[0] + (b_[0] - a[0]) * (p.y - a[1]) / (b_[1] - a[1])
                if abs(p.x - x) < 9:
                    block.append((round(p.x, 1), round(p.y, 1), round(p.z, 1)))
        print('  FIT %-20s r %.1f top %.1f way %d %s' % (o.name, far, top, len(block), block[:4]))


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def sunbeam(coll):
    """Render only: the dusty shaft of daylight under the cave-in (a Beam in the game)."""
    b = bmesh.new()
    top, bot = Vector((-13.2, -14.6, 23.4)), Vector((-10.6, -11.2, 0.1))
    n = 14
    ra = [[c + Vector((r * math.cos(6.2832 * i / n), r * math.sin(6.2832 * i / n), 0)) for i in range(n)] for c, r in ((top, 1.9), (bot, 4.4))]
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
    mth.inputs[1].default_value, mth.inputs[2].default_value = -0.06, 0.048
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
    for p, e in (((3, -12, 13), 3000), ((3, 10, 13), 2500), ((-3, 0, 20), 2500), ((-2, -40, 9), 700), ((-2, 42, 9), 700)):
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
        ((5.2, -20.6, 13.6), (-6.8, 6.5, 5.9), 15.5),       # (1) inside, from the south-east under the roof
        ((60.0, -20.0, 56.0), (-1.0, -0.5, 4.5), 34),       # (2) cutaway 3/4: roof and near walls lifted off
        ((1.0, 21.8, 6.6), (0.5, -4.0, 7.6), 15),          # (3) coming in from the Ashen side
        ((-4.2, -33.0, 5.6), (-3.2, 0.0, 8.0), 20),         # (4) player's eye in the Meadows passage
        ((0, 0, 200), (0, 0.001, 0), 0),                    # (5) plan
        ((7.0, 3.0, 5.6), (-14.0, -9.0, 5.0), 18),          # (6) detail: wheel, helmets, cave-in
        ((-8.0, 6.0, 5.6), (-13.9, 19.0, 4.6), 24),        # (7) detail: boarded tunnel, chute
        ((-6.0, 4.0, 5.6), (18.0, 6.0, 7.0), 18),           # (8) detail: crusher, incline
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
            cam.data.ortho_scale = 84.0
            cam.rotation_euler = (0, 0, 0)
        cam.data.clip_start, cam.data.clip_end = 0.3, 500
        cam.data.shift_y = 0.0
        for o in ctx:                                      # the cutaway hides what stands before the camera
            hide = False
            if i in (2, 5):
                hide = o.name in ('ctx_roof', 'ctx_ps') or o.name == 'ctx_pn'
                if o.name.startswith('ctx_w') and i == 2:
                    c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
                    hide = Vector((c.x, c.y)).dot(Vector((loc[0], loc[1])).normalized()) > 2
            o.hide_render = hide
        sky.hide_render = i not in (2, 5)
        sc.render.filepath = os.path.join(OUT, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath, flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in (shaft, lift, big_wheel, tracks, gallery, footing, train, crusher, hut, frames, veins, story, cavein, meadow_side, ashen_side):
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
