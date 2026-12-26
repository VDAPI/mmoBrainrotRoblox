"""Dolina Lodowych Wilkow v01 (swiat.dolina-wilkow): the home of the ice wolves in Lodowe Szczyty (lvl 70-75).

The landmark is a 63-stud mass of ice on a foot of slate, cut by the wind into the profile of a howling wolf: seen
from the road (from -Y) the muzzle points up to the left, the ears and the mane of ice blades stream to the right.
The ice lies in wind-worn layers; pale blue light glows out of the seams, the eye hollow and the open jaws. Behind it
a glacier tongue, split in two by a deep crevasse with a walkable floor and blue light; over the split an ice bridge
(z 24) that a broad snow ramp reaches from the plaza's east side. Three ice-wolf dens under slate slabs (frosted fur
tufts, old clean bones, paw tracks), a rock stack as the snow leopard's perch, wind-carved drifts, dwarf pines bowed by
snow, boulders in shells of ice, a lost trapper's cache with its lantern still burning, a line of old waymarkers.
In front a wide flat snow floor for the pack.

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up). Origin = the middle of the model at the snow's level; the road
comes from -Y through the two tall waymarkers. One object per element group (wilki_<group>) with its own material
slots, object origin = bottom centre; the 1-stud marker cube `world_ice_wolf_valley_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--pct 50] [--scratch DIR]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.geometry import tessellate_polygon

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = arg('--scratch', HERE)            # previews go elsewhere: no GLB is written there
VER = arg('--ver', 'v03')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_ice_wolf_valley_01'
PREFIX = 'wilki_'

PAL = {
    # slate (a little warmer than the yetis' cliff), the dark of the dens
    'skala': '#5F6673', 'skala2': '#757C89', 'skala3': '#4A505E', 'rysa': '#262B36', 'rysa2': '#98A0AE', 'mrok': '#0A0E18',
    # snow: fresh, shaded, trodden, tracks
    'snieg': '#E4EAF1', 'snieg2': '#CBD6E4', 'udeptany': '#B9C5D6', 'slad': '#8C9FBC', 'slad2': '#7388A9',
    # ice: wind-polished, blue, deep; the glowing walls and seams
    'lod': '#BFE3F0', 'lod2': '#86BCD6', 'lod3': '#4F8DB4', 'lod_g': '#2C86C8', 'lod_blask': '#9BEAFF',
    # dwarf pines
    'igly': '#24442F', 'igly2': '#2F5640', 'kora': '#3B2E26',
    # fur, bones
    'futro': '#C9D4E2', 'futro2': '#8FA3BF', 'kosc': '#DCD0B4', 'kosc2': '#B8AA8C', 'oczodol': '#18161A', 'rog': '#5E5246',
    # the trapper's cache, the waymarkers
    'drewno': '#6B4A30', 'deski': '#8A6644', 'skora': '#654A38', 'plotno': '#7F5A42', 'metal': '#2B2B30', 'lina': '#A8946C',
    'ogien': '#FFB35C', 'znak': '#8F5A3E', 'slup': '#7F7D7C',
}
EMIT = {'lod_g': 0.5, 'lod_blask': 1.7, 'ogien': 4.0}
ROUGH = {'lod': 0.25, 'lod2': 0.25, 'lod3': 0.25, 'lod_g': 0.18, 'lod_blask': 0.2, 'snieg': 0.8, 'metal': 0.5}
METAL = {'metal': 0.5}
CTX = {'c_snow': '#DDE4EE', 'c_snow2': '#C9D3E0', 'c_rock': '#5C6880', 'c_rock2': '#4E5970', 'c_road': '#A7AFBC',
       'c_far': '#46506E', 'c_far2': '#3A4462', 'c_farsnow': '#CCD6E6', 'c_man': '#3C4560', 'c_man2': '#8E4A26',
       'c_wolf': '#8FA6C4', 'c_wolf2': '#C6D3E4', 'c_leo': '#C9C5BE', 'c_leo2': '#55555E', 'c_eye': '#9BEAFF'}
EMIT['c_eye'] = 3.0
ALLPAL = dict(PAL, **CTX)
LIGHTS = []
ICE = ('lod', 'lod2', 'lod3')
ROCK = ('skala', 'skala2', 'skala3')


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


def star_tier(m, c, r, h, n, seed, droop=0.8, inner=0.62):
    """One storey of a fir: a shallow star-shaped cone with drooping boughs."""
    rr = random.Random(seed)
    x, y, z = c
    a0 = rr.uniform(0, 6)
    ring = []
    for i in range(2 * n):
        a = a0 + math.pi * i / n
        rad = r * (rr.uniform(0.9, 1.08) if i % 2 == 0 else inner)
        ring.append((x + rad * math.cos(a), y + rad * math.sin(a), z - (droop if i % 2 == 0 else 0.15 * droop)))
    apex, low = (x, y, z + h), (x, y, z + h * 0.12)
    for i in range(2 * n):
        j = (i + 1) % (2 * n)
        poly(m, [ring[i], ring[j], apex])
        poly(m, [ring[j], ring[i], low])


BONES = []        # where bones lie on the ground: no print under them


def bone(a, b_, r, m='kosc'):
    a, b_ = Vector(a), Vector(b_)
    BONES.extend((XF @ a.lerp(b_, k)).to_2d() for k in (0, 0.5, 1))
    d = (b_ - a).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d)
    # the shaft widens into its ends; on each two solid knuckles that overlap it and one another
    tube(m, [a, a + d * r * 2.2, b_ - d * r * 2.0, b_], [r * 1.05, r * 0.72, r * 0.66, r * 0.95], 5)
    for p, e, k in ((a, -1, 1.0), (b_, 1, 0.9)):
        for o in (-1, 1):
            q = p + d * e * r * 0.35 + side * o * r * 0.72
            hull(m, [q + (d * u + side * v + up * w) * r * k for u, v, w in ((-1.15, 0, 0), (1.0, 0.15 * o, 0), (0, -1, 0), (0, 1, 0), (0.1, 0, -1), (0.1, 0, 1),
                                                                             (0.7, 0.65, 0.6), (0.7, -0.65, 0.6), (0.7, 0.65, -0.6), (0.7, -0.65, -0.6))])


def tube(m, pts, radii, n=4, flat=1.0):
    """One bent bone or horn: a single skin swept along `pts` with a shared ring at every bend, so no joint opens."""
    pts = [Vector(p) for p in pts]
    rings = []
    d = (pts[1] - pts[0]).normalized()
    side = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
    b = bmesh.new()
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        r = radii[i]
        rings.append([b.verts.new(p + side * r * math.cos(a) + up * r * flat * math.sin(a)) for a in [2 * math.pi * (k + 0.5) / n for k in range(n)]])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            b.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    b.faces.new(rings[0][::-1])
    b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def skull(c, s, yaw, horns=True, roll=0.0):
    """An old, clean skull of a mountain ram: a domed brain case, brow ridges, a tapering muzzle with its nose hollow."""
    with place(c, rz=yaw, ry=roll):
        BONES.extend((XF @ Vector((0, y * s, 0))).to_2d() for y in (0.6, 0.0, -0.7, -1.4))
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in ((-0.42, 0.55, 0.1), (0.42, 0.55, 0.1), (-0.5, -0.3, 0.12), (0.5, -0.3, 0.12), (-0.6, -0.22, 0.72), (0.6, -0.22, 0.72),
                                                            (-0.45, 0.5, 0.75), (0.45, 0.5, 0.75), (-0.28, 0.05, 1.05), (0.28, 0.05, 1.05), (0, 0.72, 0.5))])
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in ((-0.4, -0.2, 0.1), (0.4, -0.2, 0.1), (-0.36, -0.2, 0.84), (0.36, -0.2, 0.84), (-0.2, -1.5, 0.05), (0.2, -1.5, 0.05),
                                                            (-0.15, -1.45, 0.36), (0.15, -1.45, 0.36), (-0.22, -0.95, 0.5), (0.22, -0.95, 0.5))])
        hull('oczodol', [(x * s, y * s, z * s) for x in (-0.09, 0.09) for y, z in ((-1.53, 0.14), (-1.51, 0.32), (-1.2, 0.3))])
        for sx in (-1, 1):
            hull('oczodol', [(sx * x * s, y * s, z * s) for x, y, z in ((0.36, -0.46, 0.44), (0.4, -0.5, 0.66), (0.57, -0.3, 0.7), (0.58, -0.28, 0.42), (0.3, -0.2, 0.55))])
            if horns:
                H = ((0.3, 0.12, 0.9), (0.62, 0.42, 1.28), (1.02, 0.72, 1.2), (1.3, 0.8, 0.8), (1.36, 0.55, 0.52), (1.28, 0.17, 0.46), (1.18, -0.12, 0.66))
                BONES.extend((XF @ Vector((sx * u * s, v * s, w * s))).to_2d() for u, v, w in H)      # (the horns reach the snow far out)
                tube('rog', [(sx * u * s, v * s, w * s) for u, v, w in H], [q * s for q in (0.27, 0.26, 0.23, 0.2, 0.16, 0.11, 0.04)], 5)


def group(name):
    global G
    G = name


def icicle(p, ln, r=0.3, m='lod', n=3, rot=0.3):
    hull(m, [(p[0] + r * math.cos(2 * math.pi * k / n + rot), p[1] + r * math.sin(2 * math.pi * k / n + rot), p[2])
             for k in range(n)] + [(p[0], p[1], p[2] - ln)])


def blade(m, p, d, L, w, t, flat=(0, 1, 0)):
    """A wind-cut blade of ice from p along d: broad at a third of its length, ending in a point; thin along `flat`."""
    p, d = Vector(p), Vector(d).normalized()
    f = Vector(flat)
    f = (f - d * f.dot(d)).normalized()
    s = d.cross(f)
    pts = [p + s * w * 0.7 - d * 1.5, p - s * w * 0.7 - d * 1.5, p + f * t - d, p - f * t - d, p + d * L * 0.35 + s * w,
           p + d * L * 0.3 - s * w * 0.8, p + d * L * 0.3 + f * t, p + d * L * 0.3 - f * t, p + d * L + s * w * 0.12]
    hull(m, pts)


def prism(m, q, z0, z1, taper=0.9, rr=None, jz=0.0, shift=(0, 0)):
    """A block over the polygon q (x, y points) from z0 to z1, its top narrower, uneven and shifted."""
    cx, cy = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
    pts = [(x, y, z0) for x, y in q]
    pts += [(cx + (x - cx) * taper + shift[0], cy + (y - cy) * taper + shift[1], z1 + (rr.uniform(-jz, jz) if rr else 0)) for x, y in q]
    hull(m, pts)


def ngon(cx, cy, rx, ry, n, rr, a0=0.0, j=0.14):
    return [(cx + rx * rr.uniform(1 - j, 1 + j) * math.cos(a0 + 2 * math.pi * i / n),
             cy + ry * rr.uniform(1 - j, 1 + j) * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def crag(x, y, rx, ry, h, seed, lean=(0, 0), layers=3, snow=True, z=-1.5, ms=ROCK):
    """An outcrop of slate in thick tilted layers, each a little off the one below, snow on its steps and top."""
    rr = random.Random(seed)
    n = 7
    a0 = rr.uniform(0, 1)
    z0 = z
    for k in range(layers):
        t = k / layers
        s = 1 - 0.5 * t
        last = k == layers - 1
        hh = (h - z) / layers * rr.uniform(0.9, 1.1)
        cx, cy = x + lean[0] * t + rr.uniform(-0.1, 0.1) * rx, y + lean[1] * t + rr.uniform(-0.1, 0.1) * ry
        q = ngon(cx, cy, rx * s, ry * s, n, rr, a0 + k * 0.35, 0.2)
        da = rr.uniform(0, 6.28)
        tp = 0.5 if last else 0.8
        sl = (0.20 if last else 0.10) * hh
        top = []
        for px, py in q:
            f = ((px - cx) / rx * math.cos(da) + (py - cy) / ry * math.sin(da)) / s
            top.append((cx + (px - cx) * tp + lean[0] * 0.3, cy + (py - cy) * tp + lean[1] * 0.3, z0 + hh + f * sl + rr.uniform(-0.05, 0.05) * hh))
        hull(ms[(k + seed) % 3], [(px, py, z0 - 0.5) for px, py in q] + [(cx + (px - cx) * 1.04, cy + (py - cy) * 1.04, z0 + hh * 0.45) for px, py in q[::2]] + top)
        z0 += hh
        if snow and (last or rr.random() < 0.45):
            c = Vector((sum(p[0] for p in top) / n, sum(p[1] for p in top) / n, 0))
            e = 1.12 if last else 1.02
            hull('snieg', [(c.x + (p[0] - c.x) * e, c.y + (p[1] - c.y) * e, p[2] - 0.55) for p in top] + [(c.x + (p[0] - c.x) * 0.62, c.y + (p[1] - c.y) * 0.62, p[2] + 0.8) for p in top])


# ---------------------------------------------------------------- the wolf of ice
WX, WY, WZ = -21.0, 5.0, 42.5              # the skull's middle
MA = math.radians(50)                       # the muzzle's rise
F = Vector((-math.cos(MA), 0, math.sin(MA)))      # along the muzzle
D = Vector((math.sin(MA), 0, math.cos(MA)))       # the brow's side


def hp(a, b, y):
    return Vector((WX, WY, WZ)) + F * a + D * b + Vector((0, y, 0))


def ring_h(a, up, dn, w, sk=0.0):
    out = []
    for s in (-1, 1):
        out += [hp(a + sk, up, s * w * 0.38), hp(a + sk * 0.4, up * 0.45, s * w), hp(a, -dn * 0.35, s * w * 0.92), hp(a - sk * 0.5, -dn, s * w * 0.5)]
    return out


def wolf():
    rr = random.Random(41)
    # ---- the glowing heart: a core seen in the seams between the layers
    group('wilk_blask')
    NECK = [(-7.0, -1.5, 25.5, 17.5), (-7.6, 7.0, 21.5, 15.5), (-8.8, 14.5, 17.8, 13.4), (-10.8, 21.5, 15.0, 11.6), (-13.8, 28.0, 12.8, 10.2), (-17.2, 34.0, 11.0, 9.2),
            (-19.5, 39.5, 9.8, 8.4)]

    def nring(i, k=1.0, dz=0.0, dx=0.0, a0=0.2):
        x, z, rx, ry = NECK[i]
        tilt = 0.10 * i          # the layers tip with the neck's bend
        out = []
        for j in range(9):
            a = a0 + 2 * math.pi * j / 9
            px = rx * k * math.cos(a)
            out.append(Vector((x + dx + px, WY + 1.5 - 0.25 * i + ry * k * math.sin(a), z + dz + px * tilt * 0.55)))
        return out
    hull('lod_blask', nring(5, 0.8) + ring_h(-4, 5.6, 4.6, 5.8) + ring_h(2, 6.6, 4.6, 6.6))
    hull('lod_blask', ring_h(1, 6.0, 3.2, 6.2) + ring_h(10, 3.6, 1.0, 4.0) + ring_h(17, 2.6, 0.7, 2.9))
    # long cracks with light deep inside, running up the neck between the plates of ice
    for s, x0, x1, z0, z1, w in ((-1, -15, -14.5, 13, 27, 0.8), (-1, -5.5, -9.5, 7, 21, 0.9), (-1, -21, -20, 24, 35, 0.6), (1, -12, -13, 12, 27, 0.8), (1, -3, -7, 8, 20, 0.8)):
        k = next(j for j in range(6) if NECK[j + 1][1] > (z0 + z1) / 2)
        ry = NECK[k][3]
        blade('lod_blask', (x0, WY + 1.5 + s * ry * 1.03, z0), (x1 - x0, -s * 3.4, z1 - z0), z1 - z0, w, 1.0, (0, 1, 0))
    # ---- the neck and the chest: a leaning mass of old blue ice
    group('wilk_szyja')
    mats = ('lod3', 'lod3', 'lod2', 'lod2', 'lod2', 'lod')
    for i in range(6):
        lo = [p + Vector((rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), rr.uniform(-0.6, 0.3))) for p in nring(i, 0.97)]
        hi = [p + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), rr.uniform(-0.2, 0.7))) for p in nring(i + 1, 0.99)]
        hull(mats[i], lo + hi)
    # the coat: plates of paler ice (slate low down) hanging one over another like shaggy fur, swept back by the wind
    group('wilk_futro')
    for i in range(1, 7):
        n = (13, 12, 11, 10, 9, 9)[i - 1]
        x, z, rx, ry = NECK[i]
        for j in range(n):
            a = 2 * math.pi * (j + 0.5 * (i % 2) + rr.uniform(-0.16, 0.16)) / n
            o = Vector((math.cos(a), math.sin(a), 0))
            if o.y > 0.55 and i < 3:
                continue                      # hidden against the glacier
            p = Vector((x + rx * o.x * 1.0, WY + 1.5 - 0.25 * i + ry * o.y * 1.0, z + 0.55 * rx * o.x * 0.1 * i + rr.uniform(0.3, 1.8)))
            L = rr.uniform(8.6, 12.5) * (1.12 - 0.05 * i)
            w = 2 * math.pi * (rx + ry) / 2 / n * rr.uniform(0.52, 0.68)
            d = Vector((0.34 + 0.12 * abs(o.y), 0, -1)) + o * (0.24 if o.x > 0 else 0.12) - Vector((o.x * 0.12, 0, 0)) + Vector((0, o.y * 0.12, 0))
            if i <= 2 and p.x + d.x * L > 9.5 and p.y < 12:
                continue                      # the mouth of the split stays open
            if i == 1:
                m = ROCK[j % 3]
            elif i == 2:
                m = ('skala2', 'lod2', 'lod', 'lod2')[j % 4]
            else:
                m = ('lod', 'lod2', 'lod', 'lod', 'lod3')[(j * 2 + i) % 5]
            blade(m, p, d, L, w, 1.5, o)
    # ---- the mane: blades of ice streaming back from the nape
    group('wilk_grzywa')
    for i, (x, z, y, L, w, up) in enumerate(((-8.5, 39.5, 0, 9.5, 2.8, 0.30), (-7.0, 36.5, -4.5, 9, 2.7, 0.08), (-7.0, 37, 5, 9, 2.7, 0.12), (-4.0, 32, 0, 11.5, 3.3, 0.12),
                                             (-2.5, 28, -6.5, 10.5, 3.2, -0.12), (-2.5, 28.5, 7, 10, 3.0, -0.08), (0.5, 24, 0, 12, 3.6, -0.02), (3.5, 18.5, -6, 11, 3.2, -0.25), (4.5, 16, 3, 11, 3.6, -0.2))):
        blade(ICE[(i * 2) % 3] if i % 3 else 'lod', (x - 2, WY + y, z), (1, y * 0.03, up), L, w, 1.9, (0, 1, 0.2))
    # ---- the head: skull, stop, muzzle, the open lower jaw
    group('wilk_glowa')
    hull('lod', ring_h(-7.5, 6.8, 6.4, 7.4, -1) + ring_h(-1.2, 8.8, 6.6, 9.0) + ring_h(0.6, 8.6, 6.0, 8.8))
    hull('lod2', ring_h(1.2, 8.5, 5.0, 8.7) + ring_h(6.2, 5.8, 2.0, 6.0, 0.6))
    hull('lod', ring_h(6.2, 5.9, 1.6, 6.1) + ring_h(12.4, 4.7, 1.5, 4.8, 0.4))
    hull('lod2', ring_h(12.7, 4.9, 1.6, 4.9) + ring_h(18.6, 4.2, 1.5, 4.2, 0.4) + ring_h(20.2, 3.0, 0.7, 3.2))
    hull('skala3', [hp(a, b, y) for a, b, w in ((18.2, 4.7, 1.9), (21.2, 3.9, 1.7), (21.5, 1.6, 1.2), (19.5, 1.4, 1.6)) for y in (-w, w)])
    ja = math.radians(27)
    jd = F * math.cos(ja) - D * math.sin(ja)     # the lower jaw's line, dropped towards the throat
    jn = F * math.sin(ja) + D * math.cos(ja)
    j0 = hp(2.0, -4.6, 0)

    def jr(a, up, dn, w):
        return [j0 + jd * a + jn * b + Vector((0, s * w * k, 0)) for s in (-1, 1) for b, k in ((up, 0.8), (0, 1), (-dn, 0.55))]
    hull('lod2', jr(-4, 1.2, 4.6, 5.8) + jr(6.5, 0.7, 3.4, 4.2))
    hull('lod', jr(6.7, 0.7, 3.4, 4.2) + jr(13.0, 0.9, 2.0, 3.0) + jr(14.6, 1.2, 0.3, 1.9))
    hull('lod_g', [hp(3.5, -1.6, y) for y in (-4.4, 4.4)] + [j0 + jd * 5.5 + jn * 0.7 + Vector((0, y, 0)) for y in (-2.8, 2.8)] + [hp(9, -0.4, y) for y in (-3, 3)] + [j0 + Vector((0, y, 0)) for y in (-4, 4)])
    # fangs: icicles of the open jaws
    for s in (-1, 1):
        for a, L, r in ((17.2, 4.0, 0.95), (14.0, 1.7, 0.7), (11.6, 2.0, 0.7), (9.4, 1.6, 0.65)):
            c = hp(a, -1.2, s * (3.1 + (18 - a) * 0.07))
            hull('lod', [c + F * r, c - F * r, c + Vector((0, r * 0.8, 0)), c - Vector((0, r * 0.8, 0)), c - D * L - F * 0.3])
        for a, L, r in ((12.6, 3.3, 0.8), (9.6, 1.5, 0.6)):
            c = j0 + jd * a + jn * 0.5 + Vector((0, s * (2.1 + (13 - a) * 0.14), 0))
            hull('lod', [c + F * r, c - F * r, c + Vector((0, r * 0.8, 0)), c - Vector((0, r * 0.8, 0)), c + jn * L])
        # the ears laid back, a deeper hollow inside
        eb = [hp(-7.6, 4.6, s * 5.0), hp(-0.6, 7.2, s * 4.4), hp(-3.6, 5.4, s * 8.0), hp(-4.4, 7.4, s * 2.2)]
        tip = hp(-5.4, 20.0, s * 7.6)
        hull('lod', eb + [tip, hp(-6.2, 11.5, s * 5.6), hp(-1.8, 12.0, s * 6.0)])
        hull('skala3', [hp(-5.6, 7.0, s * 7.6), hp(-1.7, 8.2, s * 6.6), hp(-5.0, 16.8, s * 7.5), hp(-3.6, 9.5, s * 7.4 + s * 0.5)])
        # the eye: a slanted hollow under the brow, light deep inside
        hull('lod3', [hp(1.0, 6.4, s * 7.6), hp(6.6, 3.8, s * 6.2), hp(6.8, 1.6, s * 6.2), hp(0.6, 2.8, s * 8.9), hp(1.4, 4.4, s * 9.2), hp(5.8, 2.6, s * 6.9)])
        hull('lod_blask', [hp(1.6, 5.0, s * 8.8), hp(5.4, 3.1, s * 7.0), hp(4.8, 2.3, s * 7.2), hp(1.9, 3.4, s * 9.1), hp(3.4, 3.4, s * 8.55), hp(3, 3.6, s * 6)])
        hull('lod', [hp(-0.8, 8.0, s * 7.4), hp(7.4, 4.9, s * 5.2), hp(7.2, 3.6, s * 6.9), hp(-0.6, 5.2, s * 9.9), hp(2.8, 5.1, s * 9.5), hp(2.6, 6.8, s * 7.0)])
        # the cheek's ruff
        for i, (a, b, L, w) in enumerate(((-1.0, -1.0, 9.0, 2.2), (-0.6, -4.2, 8.5, 2.0), (-3.5, 2.6, 8.0, 2.0))):
            blade(ICE[(i + 1) % 3], hp(a, b, s * 7.9), -F * 0.9 - D * (0.5 - 0.25 * i) + Vector((0, s * 0.35, 0)), L, w, 1.1, (0, 1, 0))
    # snow lying where it can: on the brow, the back of the neck, the mane's upper blades
    group('wilk_snieg')
    hull('snieg', [hp(a, b, y) for a, b, w in ((-7.0, 6.6, 3.0), (-1.5, 9.3, 3.4), (1.2, 8.9, 3.0), (6.0, 6.1, 1.8), (-1.5, 8.2, 5.0)) for y in (-w, w)])
    hull('snieg', [hp(a, b, y) for a, b, w in ((7.5, 5.7, 1.5), (11.5, 5.4, 1.9), (17.0, 4.9, 1.6), (12.0, 4.4, 2.9)) for y in (-w, w)])
    for x, z, L, w, sl in ((-6.5, 35.5, 4, 4, -0.9), (0.5, 27, 5, 5.5, -0.7), (7.5, 18.6, 5.5, 6.5, -0.75)):
        hull('snieg', [(x + u * L, WY + 1.5 + v * w, z + u * L * sl + h) for u, v, h in ((-1, 0.5, 0), (-1, -0.5, 0), (0, 1, -0.4), (0, -1, -0.4), (1, 0.8, 0), (1, -0.8, 0), (0, 0.5, 1.6), (0, -0.5, 1.6), (0.6, 0, 1.6), (-0.6, 0, 0.9), (0, 0, -1.5))])
    # ---- the foot of slate the ice grew on
    group('wilk_skala')
    for i, (x, y, rx, ry, h, ln) in enumerate(((-38, 6, 9, 9, 13, (3, 0)), (-31, -7, 8, 7, 10.5, (2, 2)), (-3, -9.5, 7.5, 6.5, 12, (-1, 3)), (8.0, -4, 6, 7, 9, (-2, 2)), (-46, 14, 8, 9, 17, (3, -1)),
                                              (-37, 21, 9, 9, 20, (3, -2)), (-47, 1, 5.5, 5, 6, (1, 1)))):
        crag(x, y, rx, ry, h, 60 + i, ln, 3)
    LIGHTS.append(((-33, WY - 13, 40), 900, (0.45, 0.8, 1.0)))
    LIGHTS.append(((-14, WY - 19, 24), 700, (0.45, 0.8, 1.0)))


# ---------------------------------------------------------------- the glacier and its split
BZ = 24.0                  # height of the walkable top and of the bridge


def split(y):
    """Middle of the crevasse at y."""
    return 20.0 + 3.6 * math.sin((y - 4) / 13.0)


def half(y):
    return 7.6 - max(0.0, y - 34) * 0.10


RAMP = [(35.0, -46.0, 0.0), (49.0, -39.0, 4.2), (56.5, -24.0, 9.6), (57.5, -6.5, 15.2), (53.5, 10.0, 20.2), (45.0, 22.0, BZ), (36.5, 29.5, BZ)]
BY = 33.0                  # the bridge's y
PATHS = [[(45, 22), (36.5, 29.5), (split(BY) + 7, BY)], [(split(BY) - 7, BY), (6, 32), (1.5, 24), (3.0, 17.0)]]


def dseg(px, py, pts):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
    return best


def glacier():
    rr = random.Random(71)
    # ---- the walls of the split: tall leaning panels, darker and brighter towards the depth
    ys = [5.0, 11.5, 18, 25, 32, 39, 46, 53, 60]
    group('szczelina')
    for i in range(len(ys) - 1):
        a, b = ys[i], ys[i + 1]
        for s in (-1, 1):
            pathy = 14 < (a + b) / 2 < 36
            top = BZ - 0.6 if abs((a + b) / 2 - BY) < 7 or (s < 0 and pathy) else BZ + rr.uniform(3, 9) + max(0, a - 34) * 0.25
            if a < 6:
                top = 19 if s > 0 else 17.0
            zs = [-1.2, top * rr.uniform(0.3, 0.42), top * rr.uniform(0.66, 0.76), top]
            for k in range(3):
                f = [half(y) + 0.2 - zz * 0.035 + rr.uniform(-0.5, 0.5) for y in (a, b) for zz in (zs[k], zs[k + 1])]
                pts = []
                for q, (y, zz) in enumerate(((a, zs[k]), (a, zs[k + 1]), (b, zs[k]), (b, zs[k + 1]))):
                    x = split(y) + s * f[q]
                    pts += [(x, y - (0.3 if y == a else -0.3), zz + (0.15 if zz > 0 else 0)), (x + s * 6, y, zz)]
                yy = (a + b) / 2
                pts.append((split(yy) + s * (half(yy) - 1.1), yy + rr.uniform(-1.5, 1.5), (zs[k] + zs[k + 1]) / 2))
                deep = i >= 2 and k < 2
                hull((('lod_g', 'lod3') if (i + k + (s > 0)) % 2 else ('lod3', 'lod_g'))[0] if deep else ('lod3', 'lod2', 'lod')[k] if (i + k) % 3 else 'lod2', pts)
            # a glowing vein between two panels
            if i in (1, 3, 5, 6):
                y = b
                x = split(y) + s * (half(y) - 0.35)
                blade('lod_blask', (x, y, 0.5), (-s * 0.03, rr.uniform(-0.2, 0.2), 1), rr.uniform(9, 14), 0.55, 0.5, (1, 0, 0))
    # the blind end: a glowing wall and a sheaf of crystals before it
    ye = 60.0
    for k, (dx, h, m) in enumerate(((-5, 30, 'lod3'), (0, 34, 'lod_g'), (5, 31, 'lod3'))):
        hull(m, [(split(ye) + dx + u, ye + v, z) for u in (-3.2, 3.2) for v, z in ((0, -1), (6, -1), (2.0, h * 0.6), (3.0, h), (6, h))] + [(split(ye) + dx, ye - 0.9, h * 0.35)])
    for i, (dx, dy, L, w) in enumerate(((-3.0, -3, 7, 1.0), (-1.2, -2, 10, 1.3), (1.4, -2.6, 8, 1.1), (3.2, -2.0, 6, 0.9), (0.4, -4.4, 4.4, 0.8))):
        blade('lod_blask' if i % 2 else 'lod', (split(ye) + dx, ye + dy, 0.6), (dx * 0.09, -0.12, 1), L, w, w * 0.8, (0, 1, 0))
    # the floor: trodden snow, a strip of bare blue ice in the depth
    L_, R_ = [], []
    for y in (2, 9, 16, 24, 32, 40, 48, 56, 60):
        L_.append((split(y) - half(y) - 0.6, y, 0.06))
        R_.append((split(y) + half(y) + 0.6, y, 0.06))
    strip('udeptany', R_, L_, closed=False)   # (its face up: Roblox draws a mesh from its front only)
    A = [(split(y) - half(y) * k, y, 0.1) for y, k in ((26, 0.1), (32, 0.45), (40, 0.6), (48, 0.6), (56, 0.5))]
    B = [(split(y) + half(y) * k, y, 0.1) for y, k in ((26, 0.1), (32, 0.4), (40, 0.55), (48, 0.62), (56, 0.5))]
    strip('lod_g', B, A, closed=False)
    LIGHTS.append(((split(24), 24, 9), 1500, (0.32, 0.68, 1.0)))
    LIGHTS.append(((split(46), 46, 10), 2200, (0.32, 0.68, 1.0)))
    LIGHTS.append(((split(12), 9, 6), 500, (0.4, 0.74, 1.0)))
    # ---- the body: a field of blocks, blue below, snow on top, seracs behind and at the front
    step = 8.6
    V = {}
    for i in range(-8, 9):
        for j in range(0, 9):
            V[i, j] = (i * step + rr.uniform(-1.7, 1.7), 4 + j * step + rr.uniform(-1.6, 1.6))
    for i in range(-8, 8):
        for j in range(0, 8):
            q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            u = cx - split(min(cy, 60))
            if cy < 61 and abs(u) < half(cy) + 5.0:
                continue
            if u < 0 and (cy < 15 or (cx < -5 and cy < 24)):
                continue                       # the wolf's place
            edge = ((cx - 4) / 55.0) ** 2 + ((cy - 22) / 47.0) ** 2
            if edge > 1 or dseg(cx, cy, [(p[0], p[1]) for p in RAMP[:5]]) < 10.5 or dseg(cx, cy, [(p[0], p[1]) for p in RAMP[:6]]) < 6.5 or (cx > 40 and cy < 12):
                continue
            dp = min(dseg(cx, cy, p) for p in PATHS)
            flat = dp < 6.5
            if flat:
                h = BZ - 0.6
            else:
                h = 20 + 17 * max(0, 1 - edge) ** 0.5 * (0.55 + 0.45 * min(1, cy / 45)) + rr.uniform(-3.5, 5.5)
                if u < 0:
                    h += 3
                if cy < 14:
                    h = rr.uniform(17, 25)
                if edge > 0.72:
                    h *= rr.uniform(0.5, 0.72)
            g = 'lodowiec_z' if u < 0 else 'lodowiec_w'
            group(g)
            z1 = h * rr.uniform(0.36, 0.52)
            lean = (rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8)) if not flat else (0, 0)
            grow = [(cx + (x - cx) * 1.08, cy + (y - cy) * 1.08) for x, y in q]
            prism('lod3' if (i + j) % 2 else 'lod2', grow, -1.5, z1, 0.97, rr, 0.9)
            um = ('lod', 'lod2')[(i * 3 + j) % 2]
            if flat:
                prism(um, q, z1 - 1.2, h, 0.97)
                continue
            # a broken top: slanted, one corner torn off, a thick pillow of snow lying down the slant
            da, sl = rr.uniform(-2.2, -0.9), rr.uniform(0.25, 0.62)
            tops = []
            for x, y in q + [((q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2), ((q[1][0] + q[2][0]) / 2, (q[1][1] + q[2][1]) / 2), ((q[2][0] + q[3][0]) / 2, (q[2][1] + q[3][1]) / 2), ((q[3][0] + q[0][0]) / 2, (q[3][1] + q[0][1]) / 2)]:
                kx, ky = cx + (x - cx) * rr.uniform(0.7, 0.95) + lean[0], cy + (y - cy) * rr.uniform(0.7, 0.95) + lean[1]
                tops.append((kx, ky, h - ((kx - cx) * math.cos(da) + (ky - cy) * math.sin(da)) * sl + rr.uniform(-0.7, 0.7)))
            hull(um, [(x, y, z1 - 1.2) for x, y in grow] + tops)
            hull('snieg' if (i + j) % 3 else 'snieg2', [(cx + (x - cx) * 1.1, cy + (y - cy) * 1.1, z - 0.9) for x, y, z in tops] + [(cx + (x - cx) * 0.72, cy + (y - cy) * 0.72, z + 1.7) for x, y, z in tops])
    # snow and broken ice lying at the front of the glacier and round the wolf's foot
    group('odlamki')
    for i, (x, y, rx, ry, h) in enumerate(((36, 6, 6, 4, 5), (30.5, -4, 3.5, 3, 2.4), (-9, -12.5, 4.5, 2.6, 2.6), (3, -10, 4, 3, 2.8), (-40, -8, 5, 3.5, 3.4), (-55, 24, 5, 7, 5), (-40, 54, 8, 6, 6), (52, 45, 6, 8, 6), (-30, -14, 4, 2.6, 2.4))):
        rock('snieg' if i % 3 else 'snieg2', (x, y, -0.3), (rx, ry, h), 1200 + i, 14, flat=0.05)
    for i, (x, y, L, w) in enumerate(((10.5, -7.5, 5.5, 1.3), (12.0, -9.0, 3.2, 0.9), (6.5, -11.5, 3.6, 1.0), (-25.5, -13.5, 4.5, 1.1), (-34.5, -13.0, 6.0, 1.4), (-36.8, -14.5, 3.6, 1.0), (32.5, 1.0, 6.5, 1.5), (31.0, -1.5, 3.8, 1.0), (-60, 13, 7, 1.6), (-58, 14.5, 4.5, 1.1))):
        blade(ICE[i % 3], (x, y, 0.4), (rr.uniform(0.1, 0.5), rr.uniform(-0.4, 0.1), 1), L, w, w * 0.8, (0.3, 1, 0))
    # slate breaking out of the ice at its foot
    group('lodowiec_skaly')
    # the hollow between the den and the ramp is filled: nothing to fall into
    for i, (x, y, rx, ry, h) in enumerate(((47.5, -13, 5.5, 7, 10.5), (49.5, 3, 6, 8, 15.5), (42.5, -21.5, 4.6, 4.6, 6.0), (47, 14, 5, 6, 19))):
        crag(x, y, rx, ry, h, 180 + i, (-1, 0), 3)
    for i, (x, y, rx, ry, h, ln) in enumerate(((45, -1, 6, 6, 13, (-1, 2)), (33.5, -2, 6.5, 6, 11.5, (0, 3)), (-44, 40, 9, 8, 21, (4, -2)), (-28, 56, 9, 7, 24, (2, -4)), (55, 32, 7, 9, 20, (-4, 0)),
                                              (47, 52, 8, 8, 22, (-3, -3)), (10, 69, 11, 5, 17, (0, -3)), (-52, 27, 6, 7, 12, (2, 0)), (31, 67, 8, 5, 14, (0, -2)))):
        crag(x, y, rx, ry, h, 160 + i, ln, 3)


def ribbon(m, pts, w, z=0.0, thick=1.4, lip=0.45, seed=0):
    """A walkable band of snow along pts (x, y, z), level across, its edges rounded over."""
    P = [Vector(p) for p in pts]
    fr = []
    for i in range(len(P)):
        d = P[min(len(P) - 1, i + 1)] - P[max(0, i - 1)]
        d.z = 0
        d.normalize()
        fr.append((P[i] + Vector((0, 0, z)), Vector((d.y, -d.x, 0))))
    for (p, n), (q, o) in zip(fr, fr[1:]):
        hull(m, [c + k * s * v + Vector((0, 0, dz)) for c, k in ((p, n), (q, o)) for s in (-1, 1) for v, dz in ((w, 0), (w + lip, -0.6), (w * 0.9, -thick))])
    return fr


def ramp():
    group('rampa')
    fr = ribbon('snieg', RAMP, 5.0)
    rr = random.Random(300)
    for i in range(len(fr) - 1):
        core = []
        for p, n in (fr[i], fr[i + 1]):
            for s in (-1, 1):
                core += [p + n * s * 4.7 + Vector((0, 0, -0.9)), Vector((p.x, p.y, -1)) + n * s * (6.0 + p.z * 0.16)]
        hull(ROCK[i % 3] if i < 5 else 'lod3', core)
    # low snow banks along both edges, broken, so that the way reads as wind-packed snow
    for i in range(22):
        t = 0.5 + i * 0.195
        j = int(t)
        p = fr[j][0].lerp(fr[j + 1][0], t - j)
        n = fr[j][1]
        c = p + n * (4.35 if i % 2 else -4.35)
        d = fr[j + 1][0] - fr[j][0]
        with place((c.x, c.y, p.z - 0.25), rz=math.atan2(d.y, d.x), ry=-math.atan2(d.z, math.hypot(d.x, d.y))):
            rock('snieg' if i % 3 else 'snieg2', (0, 0, 0), (rr.uniform(2.4, 3.8), rr.uniform(0.6, 0.85), rr.uniform(0.8, 1.3)), 1300 + i, 11, flat=0.2)
    for i in range(15):
        t = 1.3 + i * 0.25
        j = int(t)
        p = fr[j][0].lerp(fr[j + 1][0], t - j)
        n = fr[j][1]
        c = p - n * (5.4 + p.z * 0.03) * (1 if n.x > 0 else -1)
        L = p.z * rr.uniform(0.45, 0.95)
        for w_, L_ in ((1.3, L), (0.8, L * 0.6)):
            blade(ICE[(i + (w_ < 1)) % 3], (c.x + (1.0 if w_ < 1 else 0), c.y + (1.3 if w_ < 1 else 0), p.z - 3.2), (-0.06 * (1 if n.x > 0 else -1), 0, -1), L_, w_, 0.7, tuple(n))
    # drifts and rocks against its outer side
    for i in range(12):
        t = 0.7 + i * 0.33
        j = int(t)
        p = fr[j][0].lerp(fr[j + 1][0], t - j)
        n = fr[j][1]
        s = 1 if i % 3 else -1
        if s < 0 and p.y > -10:
            s = 1
        c = Vector((p.x, p.y, 0)) + n * s * (7.0 + p.z * 0.14)
        if i % 2:
            rock('snieg', (c.x, c.y, -0.3), (rr.uniform(3.6, 5), rr.uniform(2.6, 3.6), 1.5 + p.z * 0.3), 310 + i, 12, flat=0.05)
        else:
            crag(c.x, c.y, rr.uniform(2.6, 3.6), rr.uniform(2.6, 3.6), 2 + p.z * 0.72, 330 + i, (0, 0), 2)
    # the walkable top on both sides of the split
    group('szczyt')
    ribbon('snieg', [(39, 27.5, BZ), (33, 32, BZ), (split(BY) + 6.0, BY, BZ)], 4.6, -0.05)
    ribbon('snieg', [(split(BY) - 6.0, BY, BZ), (6, 32, BZ), (1.5, 25, BZ), (3.0, 16.5, BZ)], 4.8, -0.05)
    # the bridge: an arch of ice, the snow on its back
    group('most')
    xs = [split(BY) - 8.4 + 16.8 * i / 8 for i in range(9)]
    for i in range(8):
        pts = []
        for x in (xs[i], xs[i + 1]):
            u = (x - split(BY)) / 8.4
            th = 2.0 + 5.5 * abs(u) ** 1.8
            for s in (-1, 1):
                pts += [(x, BY + s * 3.9, BZ - 0.7), (x, BY + s * 4.3, BZ - 1.4), (x, BY + s * 2.6, BZ - 0.7 - th)]
        hull(('lod', 'lod2')[i % 2], pts)
        for s in (-1, 1):
            if (i + (s > 0)) % 2:
                x = (xs[i] + xs[i + 1]) / 2
                icicle((x, BY + s * 3.6, BZ - 1.6), 2.2 + 1.9 * ((i * 5 + (s > 0) * 3) % 3), 0.42, 'lod2', 4)
    hull('snieg', [(split(BY) + s * 8.6, BY + t * w, z) for s in (-1, 1) for t in (-1, 1) for w, z in ((3.9, BZ - 0.9), (3.4, BZ + 0.05))])


# ---------------------------------------------------------------- the dens, the perch, tracks and bones
def tuft(x, y, z, s, seed):
    """A tuft of frosted fur caught on the rock or lying in the snow."""
    rr = random.Random(seed)
    for k in range(5):
        a = rr.uniform(-0.9, 0.9)
        b = rr.uniform(-0.6, 0.6)
        L = s * rr.uniform(0.8, 1.3)
        p = Vector((x + a * s * 0.3, y + b * s * 0.3, z))
        t = p + Vector((a * L * 0.8, b * L * 0.8, L))
        hull('futro' if k % 2 else 'futro2', [p + Vector((0.16 * s, 0, 0)), p - Vector((0.16 * s, 0, 0)), p + Vector((0, 0.16 * s, 0)), t])


def den(x, y, rz, w, h, seed, fur=4, tip=0.13):
    """A den under a great slab: side stones, the slab with snow on it, a dark hole, a worn bed of snow and fur."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        hw = w / 2
        for s in (-1, 1):
            hull('skala3' if s < 0 else 'skala', [(s * (hw + u), v, z + (0.3 * s if z > 0 else 0)) for u, v, z in ((-0.2, -2.5, -1), (3.6, -1.6, -1), (4.2, 7, -1), (-0.4, 7, -1), (-1.4, -1.6, h), (2.6, -0.8, h + 0.5), (2.6, 7, h), (-1.6, 7, h), (1.2, -3.2, h * 0.4))])
        hull('mrok', [(s * (hw + 0.6), v, z) for s in (-1, 1) for v in (2.6, 7) for z in (-0.6, h + 0.4)])
        # the slab, tipped forward and cracked in two layers
        q = [(-hw - 5.6, -0.8), (-hw * 0.9, -4.2), (hw * 0.5, -5.4), (hw + 3.2, -2.9), (hw + 5.6, 3.0), (hw * 0.6, 9.2), (-hw - 3.6, 7.4)]
        hull('skala2', [(px, py, h - 0.3 + 0.12 * (py + 4) + dz + tip * px) for px, py in q for dz in (0, 1.6 + 0.09 * px * (1 if tip > 0 else -1))])
        q3 = [(px * 0.84 + 0.4, py * 0.8 + 1.0) for px, py in q]
        hull('skala', [(px, py, h + 1.4 + 0.12 * (py + 4) + dz + tip * px) for px, py in q3 for dz in (0, 1.5)])
        q4 = [(px * 0.8 + 0.5, py * 0.74 + 1.3) for px, py in q]
        hull('snieg', [(px * k, py * k, h + 1.4 + 0.12 * (py + 4) + tip * px + dz) for px, py in q4 for k, dz in ((1, 1.2), (0.8, 2.5))])
        for k in range(5):
            u = rr.uniform(-hw, hw)
            icicle((u, -3.9 + abs(u) * 0.12, h - 0.2 + tip * u), rr.uniform(0.8, 2.2), 0.24, 'lod', 3)
        # the bed: a ring of pushed-up snow open to the front, fur in it
        for k in range(7):
            a = 0.25 + k * 0.44
            rock('snieg2' if k % 2 else 'snieg', (2.9 * math.cos(a), 0.2 + 2.2 * math.sin(a), 0), (1.3, 1.0, 0.7), seed * 3 + k, 8, flat=0.1)
        for k in range(fur):
            a = k * 1.9
            tuft(1.5 * math.cos(a), 0.4 + 0.9 * math.sin(a), 0.1, 0.95, seed + k)
        tuft(-hw + 0.3, -2.0, h * 0.55, 0.9, seed + 11)
        tuft(hw - 0.2, -2.3, h * 0.35, 0.9, seed + 12)
        # a pair of eyes is left to the game's wolves; only bones by the door
        for k in range(4):
            a = rr.uniform(3.6, 5.8)
            d = rr.uniform(4.6, 7.0)
            p = Vector((d * math.cos(a), d * math.sin(a), 0.22))
            t = rr.uniform(0, 6.28)
            bone(p, p + Vector((math.cos(t), math.sin(t), 0)) * rr.uniform(1.5, 2.4), 0.2, 'kosc' if k % 2 else 'kosc2')


def ribs(x, y, yaw, L, s, lean=0.2):
    """What is left of an elk, sunk in the snow on its back: the spine lies along the ground, the ribs rise from it and bend
    in overhead; one is broken off short, one gone. The whole cage leans."""
    rr = random.Random(431)
    with place((x, y, -0.1), rz=yaw, rx=lean):
        n = 6
        tube('kosc2', [(-L / 2 - 0.9, 0.3, -0.5), (-L / 2, 0.05, 0.1), (0, -0.05, 0.22), (L / 2, 0.05, 0.05), (L / 2 + 1.6, -0.35, -0.35)], [0.2 * s, 0.26 * s, 0.28 * s, 0.24 * s, 0.1 * s], 5)
        for i in range(n):
            px = -L / 2 + 0.5 + (L - 1.0) * i / (n - 1)
            k = 0.78 + 0.3 * math.sin(math.pi * (i + 0.6) / n)
            hull('kosc', [(px + u * s, v * s, w * s) for u in (-0.2, 0.2) for v, w in ((-0.3, 0.0), (0.3, 0.0), (-0.16, 0.42), (0.16, 0.42))])
            for side in (-1, 1):
                if (i, side) == (4, 1):
                    continue
                sw = rr.uniform(-0.12, 0.12)
                q = [(px, side * 0.1 * s, 0.12 * s), (px + 0.1, side * 0.95 * s * k, 0.2 * s), (px + 0.2 + sw, side * 1.6 * s * k, 0.95 * s * k), (px + 0.3 + sw, side * 1.72 * s * k, 1.75 * s * k),
                     (px + 0.4 + sw, side * 1.3 * s * k, 2.45 * s * k), (px + 0.45 + sw, side * 0.62 * s * k, 2.8 * s * k)]
                rad = [0.17, 0.19, 0.18, 0.16, 0.12, 0.05]
                if (i, side) == (1, -1):
                    q, rad = q[:4], rad[:4]
                tube('kosc' if (i + side) % 3 else 'kosc2', q, [r * s for r in rad], 4, 0.72)


def scuff(x, y, yaw, r, seed, floor=True, n=7):
    """The churned snow at a den's mouth: a worn uneven patch, clods thrown up by the paws, long scrapes out of the hole."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=yaw):
        if floor:
            m = 16
            wob = [rr.uniform(0.82, 1.12) for _ in range(m)]
            loop = lambda k, z: [(r * 1.15 * k * w * math.cos(a), r * k * w * math.sin(a), z) for w, a in zip(wob, [2 * math.pi * i / m for i in range(m)])]
            poly('udeptany', loop(0.8, 0.07))
            strip('snieg2', loop(1.0, -0.06), loop(0.8, 0.07))
        for k in range(n):
            a, d = rr.uniform(0, 6.28), r * rr.uniform(0.62, 0.98)
            q = rr.uniform(0.35, 0.75)
            rock(rr.choice(('snieg', 'snieg2', 'snieg2')), (d * 1.1 * math.cos(a), d * math.sin(a), 0.0), (q * 1.5, q, q * 0.6), seed * 7 + k, 7, flat=0.2)
        for k in range(3):
            groove((-1.6 + k * 1.5 + rr.uniform(-0.3, 0.3), rr.uniform(-0.2, 0.8)), -math.pi / 2 + rr.uniform(-0.3, 0.3), rr.uniform(1.8, 2.9), 0.2)


def dens():
    group('legowiska')
    den(-17.0, -13.5, -0.10, 9.0, 6.4, 401, 5)       # the great den at the wolf's foot
    den(-52.0, -14.0, 0.95, 7.5, 5.4, 402, tip=-0.16)
    den(38.5, -10.5, -0.35, 7.5, 5.4, 403, tip=-0.12)
    group('kosci')
    ribs(-30.5, -20.3, 0.35, 7.5, 1.3)
    skull((-25.0, -22.6, -0.15), 1.25, -0.5, roll=0.16)
    rr = random.Random(450)
    for i, (x, y) in enumerate(((-27.5, -31), (-40, -24), (28, -19), (27, -11), (-6.5, -18), (-22, -41), (-35.6, -25.6), (-20.8, -31.6))):
        for k in range(2):
            t = rr.uniform(0, 6.28)
            p = Vector((x + rr.uniform(-1.4, 1.4), y + rr.uniform(-1.4, 1.4), 0.2))
            d = Vector((math.cos(t), math.sin(t), 0)) * rr.uniform(1.6, 2.6)
            if k:               # two bones never lie across each other: the second moves aside, away from the first
                mid = p + d / 2 - (first[0] + first[1]) / 2
                if mid.length < 2.6:
                    p = p + (mid.normalized() if mid.length > 0.05 else Vector((1, 0, 0))) * (2.8 - mid.length)
            first = (p, p + d)
            bone(p, p + d, 0.2, 'kosc' if k else 'kosc2')
    skull((27.6, -14.6, 0.1), 1.0, 0.7)
    skull((-43.5, -21.5, 0.1), 0.95, -0.7, False)


def perch():
    """The snow leopard's perch: a leaning stack of slabs with a flat top and a step to jump from."""
    group('czatownia')
    crag(-51.5, -37, 10.5, 9.0, 9.5, 501, (1.5, 0.5), 2, False)
    crag(-52.0, -36.5, 9.0, 7.6, 16.4, 502, (2.0, 0.5), 2, False, 4.0)
    crag(-57.5, -32.5, 5.0, 4.6, 24.0, 507, (1.5, 0), 4, True)            # the tooth at its back
    q = [(-58.5, -39), (-54, -43.0), (-46.5, -44.5), (-41.5, -41), (-43.5, -34.5), (-50, -31), (-56.5, -31.5)]
    hull('skala2', [(x, y, 14.6 + (x + 50) * 0.07 + dz) for x, y in q for dz in (0, 2.2)] + [(-51, -38, 11.0), (-55, -36, 11.0), (-49, -36, 11.0)])
    q2 = [(-51 + (x + 51) * 0.84, -37.6 + (y + 37.6) * 0.8) for x, y in q]
    hull('snieg', [(x, y, 16.5 + (x + 50) * 0.07 + dz) for x, y in q2 for dz in (0, 0.75)])
    crag(-41.0, -34.5, 4.4, 4.0, 5.2, 503, (0, 0), 2, True)
    crag(-60, -27, 4.0, 4.5, 6.5, 504, (0.5, 0), 2, True)
    tuft(-44.5, -39.5, 17.6, 1.0, 505)
    tuft(-46.0, -36.0, 17.7, 0.9, 506)
    bone((-52, -38, 17.6), (-49.8, -37.2, 17.7), 0.2)
    for k, (x, y) in enumerate(((-44, -40.7), (-47.5, -42.6), (-52, -42.4), (-56, -40.8))):
        icicle((x, y, 15.1 + (x + 50) * 0.05), (2.8, 1.8, 3.6, 2.2)[k], 0.34, 'lod', 4)


LIT = Vector((-0.8, -0.6))      # the side of a print whose thrown-up rim is light


def dish(floor, c, rim, low, zf, zr, yaw=0.0):
    """A hollow pressed into the snow: its floor, the slope up to a thin rim of pushed-out snow and that rim's outer side
    down into the ground (so it lies right on any level under it). The floor is only a little darker than the snow; one
    side of the rim is light, the opposite slope shaded. `rim`: the rim's points round `c`; `low`: how far out it runs."""
    n = len(rim)
    c = Vector(c)
    R = [Vector(p) for p in rim]
    poly(floor, [(*(c + (p - c) * (0.72 if zr > zf else 1.0)), zf) for p in R])
    for i in range(n):
        p, q = R[i], R[(i + 1) % n]
        o = (p + q) / 2 - c
        lit = (Matrix.Rotation(yaw, 2) @ o).normalized().dot(LIT)
        if zr > zf:
            a, b = c + (p - c) * 0.72, c + (q - c) * 0.72
            poly('slad2' if lit > 0.1 else floor, [(*p, zr), (*q, zr), (*b, zf), (*a, zf)])
        a, b = p + (p - c).normalized() * low, q + (q - c).normalized() * low
        poly('snieg' if lit > 0.25 else 'udeptany', [(*a, -0.05), (*b, -0.05), (*q, zr), (*p, zr)])


PRINTS = []       # every print's middle and half its length


def paw(x, y, yaw, s=0.6, kind=0, seed=0):
    """A wolf's paw print about 2 * s long, pressed into the snow: the heel pad and four toes drawn out to their claws, the
    two middle ones ahead. kind 0: clear; 1: half filled by the wind (two or three toes, a shallow heel); 2: a slip, the
    heel drawn out behind and the toes spread."""
    rr = random.Random(seed)
    j = lambda k: rr.uniform(-k, k)
    PRINTS.append((Vector((x, y)), s))
    with place((x, y, 0), rz=yaw):
        back = 0.55 if kind == 2 else 0.0
        w = 0.62 * (1 + j(0.08))
        heel = [(-0.9 - back, -w * 0.45), (-0.68 - back * 0.7, -w * 0.9), (-0.3, -w * 0.95), (0.02, -w * 0.42), (0.02, w * 0.42), (-0.3, w * 0.95), (-0.7 - back * 0.7, w * 0.9), (-0.9 - back, w * 0.4)]
        dish('udeptany' if kind == 1 else 'slad', (-0.42 * s, 0), [(u * s, v * s) for u, v in heel], 0.12 * s, 0.10, 0.12 if kind == 1 else 0.16, yaw)
        toes = [(0.12, -0.68, -0.12), (0.62, -0.28, -0.04), (0.62, 0.28, 0.04), (0.12, 0.68, 0.12)]
        if kind == 1:
            del toes[rr.randrange(4)]
        for u, v, sp in toes:
            u, v = u + j(0.05), v * (1.14 if kind == 2 else 1) + j(0.04)
            t = [(u - 0.3, v), (u + 0.06, v - 0.21), (u + 0.56, v + sp), (u + 0.06, v + 0.21)]
            dish('udeptany' if kind == 1 else 'slad', ((u + 0.08) * s, v * s), [(a * s, b * s) for a, b in t], 0.08 * s, 0.11, 0.11, yaw)


def groove(at, yaw, L, w):
    """A long scrape of one claw in the snow (inside the current `place`)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    q = [(-L / 2, 0), (-L * 0.2, -w), (L * 0.3, -w * 0.7), (L / 2, 0), (L * 0.25, w * 0.7), (-L * 0.2, w)]
    dish('slad', at, [(at[0] + u * ca - v * sa, at[1] + u * sa + v * ca) for u, v in q], 0.13, 0.13, 0.13)


def gouges(src, eye, to, n=4, L=3.0, gap=0.5, w=0.15):
    """The claw marks of a great wolf on a rock of the group `src`, laid on its real faces: rays from `eye` past `to`."""
    from mathutils.bvhtree import BVHTree
    V, T = [], []
    for m, b in BM[src].items():
        o = len(V)
        b.verts.index_update()
        V += [v.co.copy() for v in b.verts]
        T += [[o + v.index for v in f.verts] for f in b.faces]
    tree = BVHTree.FromPolygons(V, T)
    eye, to = Vector(eye), Vector(to)
    d = (to - eye).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d)

    def on(u, v):
        p, nn, _, _ = tree.ray_cast(eye + side * u + up * v, d, 60)
        if p is None:
            return None
        return p + (nn if nn.dot(d) < 0 else -nn) * 0.035          # (0.05 in the world: a cut, not a bar on the rock)
    for k in range(n):
        u0 = (k - (n - 1) / 2) * gap
        ln = L * (0.75, 1.0, 0.92, 0.66)[k % 4]
        rows = []
        for i in range(19):
            t = i / 18
            ww = w * math.sin(math.pi * (0.03 + 0.94 * t)) * 1.1
            u, v = u0 + 0.5 * (t - 0.5) * ln + 0.12 * math.sin(2.6 * t), (0.5 - t) * ln
            rows.append([on(u + o, v) for o in (-ww, 0, ww, ww + 0.035)])
        runs = [[]]                                  # (only its longest whole piece: no crumb past the rock's edge)
        for a, b in zip(rows, rows[1:]):
            if any(p is None for p in a + b) or max((a[i] - b[i]).length for i in range(4)) > 0.4:
                runs.append([])
            else:
                runs[-1].append((a, b))
        run = max(runs, key=len)
        for _ in range(3):                           # an edge of the rock between the points: lift the piece just clear of it
            for a, b in run:
                for i in range(3):
                    low = 0.0
                    for e in range(5):
                        for f in range(5):
                            q = a[i].lerp(b[i], e / 4).lerp(a[i + 1].lerp(b[i + 1], e / 4), f / 4)
                            hit = tree.ray_cast(q - d * 2, d, 4)[0]
                            if hit:
                                low = max(low, (q - hit).dot(d) + 0.03)
                    for v in (a[i], b[i], a[i + 1], b[i + 1]) if low > 0 else ():
                        v -= d * low
        for a, b in run:
            for m, i in (('rysa', 0), ('rysa', 1), ('rysa2', 2)):
                q = [a[i], b[i], b[i + 1], a[i + 1]]
                if (q[1] - q[0]).cross(q[2] - q[0]).dot(d) > 0:
                    q.reverse()
                for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    if (t[1] - t[0]).cross(t[2] - t[0]).length > 1e-6:
                        poly(m, t)


def spline(pts, closed=False, step=0.5):
    """Points `step` apart along a Catmull-Rom curve through `pts`."""
    n = len(pts)
    out = []
    for i in range(n if closed else n - 1):
        q = [Vector(pts[(i + k) % n] if closed else pts[min(max(i + k, 0), n - 1)]) for k in (-1, 0, 1, 2)]
        m = max(2, int((q[2] - q[1]).length / step))
        for j in range(m):
            t = j / m
            out.append(0.5 * (2 * q[1] + (q[2] - q[0]) * t + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * t * t
                              + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * t ** 3))
    return out if closed else out + [Vector(pts[-1])]


def tracks():
    group('slady')
    rr = random.Random(77)
    done = [(p, 1.5) for p in BONES]
    # the Elite's place: the great wolf's own prints, half as large again, pacing round its trampled circle, its claws'
    # scrapes in the snow and in the rocks at both sides
    EX, EY = -25.0, -30.0
    for k in range(13):
        a = 2.75 + k * 0.42
        q = Vector((EX + 1.0, EY + 0.6)) + Vector((math.cos(a), math.sin(a) * 0.9)) * (8.3 + (0.5 if k % 2 else -0.5))
        done.append((q, 3.1))
        if math.hypot((q.x + 33) / 4.6, (q.y + 36.5) / 3.2) < 1 or any((q - o).length < 1.9 for o in BONES):   # (the drift, a bone)
            continue
        paw(q.x, q.y, a + math.pi / 2 + rr.uniform(-0.12, 0.12), 1.02, (0, 0, 2, 0, 1)[k % 5], 900 + k)
    for x, y, yaw in ((-23.9, -35.1, 0.5), (-20.5, -27.0, -0.5)):
        with place((x, y, 0), rz=yaw):
            for k in range(4):
                groove((0.3 * abs(k - 1.4), k * 0.55), 0.05 * (k - 1.5), (2.6, 3.4, 3.1, 2.2)[k], 0.15)
        done.append((Vector((x, y)), 3.0))

    def walk(pts, size=0.6, step=2.9, gap=0.42):
        """One wolf's trail at a trot: the prints left and right of a nearly straight line, 4.3 studs apart in the world
        (the model stands at scale 1.5), each 1.85 long. Where trails cross, the later wolf's print is trodden out."""
        line = spline(pts, step=0.1)
        d, k = 0.0, 0
        for a, b in zip(line, line[1:]):
            d += (b - a).length
            if d < step:
                continue
            d = 0.0
            u = (b - a).normalized()
            q = a + Vector((-u.y, u.x)) * (gap * (1 if k % 2 else -1) + rr.uniform(-0.12, 0.12)) + u * rr.uniform(-0.25, 0.25)
            k += 1
            if all((q - o).length > r for o, r in done):
                done.append((q, 2.3))
                paw(q.x, q.y, math.atan2(u.y, u.x) + rr.uniform(-0.2, 0.2), size * rr.uniform(0.9, 1.1), rr.choice((0, 0, 0, 1, 1, 2)), len(done))
    walk([(-17, -19), (-14.5, -28), (-7, -40), (-2.5, -48), (-1.6, -60)])          # the near den, out by the gate
    walk([(-45, -18.0), (-40.5, -18.6), (-36.6, -23), (-35.0, -28.5), (-27.5, -33.4), (-15, -36.5), (0, -32.5), (17, -25), (34, -17)], 0.56)  # the far den to the east den
    walk([(20.5, 22), (19.5, 6), (14.5, -10), (9, -20), (6.5, -36), (2.2, -50), (2.0, -59)])  # the split, out by the gate
    walk([(-41, -52), (-36, -44), (-29.5, -39.5), (-24.5, -28), (-19.5, -21)], 0.66)     # the leopard's rock to the near den

    hit = [(round(p.x, 1), round(p.y, 1)) for p, s in PRINTS for o in BONES if (p - o).length < s + 0.35]
    assert not hit, ('prints under bones, skulls or horns', hit)
    print('PRINTS', len(PRINTS), 'clear of', len(BONES), 'bone points')

    # the snow churned up before the three holes
    scuff(-17.6, -19.6, -0.10, 4.2, 911, False, 6)
    scuff(-46.6, -18.6, 0.95, 3.6, 912)
    scuff(36.4, -17.0, -0.35, 3.6, 913)

    # The trodden floor of the pack: one patch from the gate over the field to the split's own floor, its rim uneven, in
    # two tones (half-trodden snow round the packed one), so no hard edge stands against the clean snow. One level: the
    # two tones share their border, nothing lies over anything, and the outer rim runs out under the snow (no lip, no
    # shadow line).
    group('plac')
    rr = random.Random(520)
    xl, xr = split(2) - half(2) - 0.6, split(2) + half(2) + 0.6
    # from the split's right corner round by the gate to its left corner: the packed snow's rim, and how far the
    # half-trodden one reaches out of it
    rim = [((xr, 2.0), 0.0), ((25.0, -4.5), 1.4), ((22.5, -11.0), 2.4), ((23.0, -17.5), 3.0), ((26.5, -19.0), 2.0), ((22.0, -23.5), 3.2),
           ((18.4, -30.0), 2.4), ((17.5, -36.5), 3.4), ((11.5, -41.5), 2.8), ((6.0, -46.0), 2.6), ((4.0, -52.0), 1.8), ((3.4, -57.5), 1.6),
           ((0.3, -60.5), 1.5), ((-3.2, -57.0), 1.6), ((-3.9, -51.0), 2.2), ((-7.5, -45.5), 2.6), ((-13.0, -42.0), 3.4), ((-19.0, -41.0), 2.4),
           ((-26.0, -41.5), 2.0), ((-30.5, -37.5), 1.6), ((-36.0, -33.0), 2.0), ((-37.5, -27.0), 1.8), ((-33.5, -23.6), 1.6),
           ((-26.0, -23.8), 1.6), ((-20.5, -22.6), 1.4), ((-17.0, -19.5), 1.6), ((-12.0, -19.8), 2.6),
           ((-5.0, -16.6), 2.8), ((2.0, -17.6), 2.4), ((7.0, -13.5), 2.6), ((9.0, -6.5), 1.6), ((xl, 2.0), 0.0)]
    line = spline([(p[0], p[1], w) for p, w in rim], step=1.7)
    inner, outer = [], []
    for i, p in enumerate(line):
        a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        u = Vector((b.x - a.x, b.y - a.y)).normalized()
        out = Vector((u.y, -u.x)) * -1.0   # the rim runs clockwise seen from above: its outside is on the left
        w = max(p.z, 0.0)
        end = i in (0, len(line) - 1)
        inner.append(Vector((p.x, p.y)) + out * (0 if end else rr.uniform(-0.45, 0.45) * min(w, 1)))
        outer.append(Vector((p.x, p.y)) + out * (0 if end else max(0.5, w * rr.uniform(0.85, 1.15))))
    low = {tuple(p) for p in outer[1:-1]}
    zz = lambda p: -0.06 if tuple(p) in low else 0.06 if p.y > 1.99 else 0.07
    for tone, loop in (('udeptany', inner), ('snieg2', None)):
        if loop:
            tri = tessellate_polygon([[Vector((p.x, p.y, 0)) for p in loop]])
            for t in tri:
                q = [loop[i] for i in t]
                if (q[1] - q[0]).cross(q[2] - q[0]) < 0:
                    q.reverse()
                poly(tone, [(p.x, p.y, zz(p)) for p in q])
        else:
            for i in range(len(inner) - 1):
                for q in ((inner[i], outer[i], outer[i + 1]), (inner[i], outer[i + 1], inner[i + 1])):
                    q = [p for k, p in enumerate(q) if all((p - o).length > 1e-4 for o in q[:k])]
                    if len(q) == 3:
                        if (q[1] - q[0]).cross(q[2] - q[0]) < 0:
                            q.reverse()
                        poly(tone, [(p.x, p.y, zz(p)) for p in q])


# ---------------------------------------------------------------- drifts, pines, boulders
def drift(x, y, L, W, h, rz, seed, m='snieg'):
    """A drift carved by the wind: a long gentle windward side, a sharp curling crest, a hollow lee."""
    rr = random.Random(seed)
    with place((x, y, 0), rz=rz):
        n = 6
        prev = None
        for i in range(n + 1):
            t = -1 + 2 * i / n
            e = max(0.0, 1 - t * t) ** 0.7
            cy = 0.25 * W * (1 - 2.2 * t * t) + rr.uniform(-0.1, 0.1) * W
            sec = [(t * L, cy - W * (0.25 + 0.9 * e), -0.3), (t * L, cy - W * 0.4 * e, h * e * 0.62), (t * L, cy + 0.12 * W * e, h * e + 0.02), (t * L, cy + 0.05 * W * e, h * e * 0.72), (t * L, cy + 0.45 * W * e + 0.1, -0.3)]
            if prev:
                hull(m, prev[:3] + [prev[4]] + sec[:3] + [sec[4]])
                if 0 < i < n:
                    hull('snieg2', [prev[2], sec[2], (prev[2][0], prev[2][1] + 0.12 * W, prev[2][2] - 0.3), (sec[2][0], sec[2][1] + 0.12 * W, sec[2][2] - 0.3), prev[3], sec[3]])
            prev = sec


def pine(x, y, h, seed, bend=0.5, az=0.0, tiers=5):
    """A dwarf mountain pine bowed over by the snow: the trunk arches away from the wind, a pillow on every storey."""
    rr = random.Random(seed)
    pts = []
    n = 6
    p = Vector((x, y, -0.4))
    an = 0.12
    dirs = []
    for i in range(n + 1):
        pts.append(p.copy())
        d = Vector((math.sin(an) * math.cos(az), math.sin(an) * math.sin(az), math.cos(an)))
        dirs.append(an)
        p = p + d * h / n
        an += bend * (0.35 + 0.32 * i)
    for i in range(n):
        limb('kora', pts[i], pts[i + 1], h * 0.042 * (1 - i / n * 0.75), h * 0.042 * (1 - (i + 1) / n * 0.75), 5)
    for k in range(tiers):
        t = 0.24 + 0.72 * k / (tiers - 1)
        i = min(n - 1, int(t * n))
        c = pts[i].lerp(pts[i + 1], t * n - i)
        r = h * 0.27 * (1 - 0.68 * t) + 0.3
        tilt = dirs[i] * 0.75
        with place(tuple(c), rz=az, ry=tilt):
            star_tier('igly' if k % 2 else 'igly2', (0, 0, 0), r, h * 0.17, 6, seed * 11 + k, droop=r * 0.42)
            ring = []
            for j in range(9):
                a = 2 * math.pi * j / 9
                q = r * rr.uniform(0.66, 0.84)
                ring += [(q * math.cos(a), q * math.sin(a), h * 0.03 - r * 0.12), (q * 0.6 * math.cos(a), q * 0.6 * math.sin(a), h * 0.03 + r * 0.30)]
            hull('snieg' if k % 2 else 'snieg2', ring + [(0, 0, h * 0.185)])


def ice_boulder(x, y, s, seed):
    """A boulder in a shell of ice: rock showing on the lee, icicles streaming with the wind, snow on top."""
    rock(ROCK[seed % 3], (x, y, s * 0.35), (s, s * 0.85, s * 0.8), seed, 12, flat=0.5)
    rock('lod2' if seed % 2 else 'lod', (x - s * 0.32, y - s * 0.22, s * 0.3), (s * 0.82, s * 0.8, s * 0.62), seed + 40, 12, flat=0.5)
    rock('snieg', (x + s * 0.05, y, s * 0.92), (s * 0.62, s * 0.55, s * 0.24), seed + 80, 10, flat=0.3)
    for k in range(3):
        blade('lod', (x + s * 0.6, y - s * 0.3 + k * s * 0.3, s * (0.75 - 0.18 * k)), (1, 0.1 * k, -0.12), s * (0.9 - 0.15 * k), s * 0.13, s * 0.1, (0, 0, 1))


def nature():
    group('zaspy')
    for i, (x, y, L, W, h, rz) in enumerate(((-24, -55, 13, 7, 3.6, 0.10), (-51, -53, 9, 6, 3.2, -0.25), (26, -59.5, 12, 6, 3.4, -0.08), (52, -51, 10, 6, 3.8, 0.45), (-59, -6, 9, 4.5, 3.0, 1.35),
                                             (-33, -36.5, 6, 3.4, 1.7, 0.2), (37, -27, 6, 4, 2.2, 0.35), (62, -14, 11, 4, 3.4, 1.5), (-57, 20, 9, 5, 4, 1.2))):
        drift(x, y, L, W, h, rz, 600 + i, 'snieg' if i % 3 else 'snieg2')
    group('sosny')
    for i, (x, y, h, b, az) in enumerate(((-36, -55, 15, 0.42, 0.1), (-44, -58.5, 11, 0.5, -0.1), (-59.5, -47, 13, 0.4, 0.2), (41, -56, 14, 0.45, 0.1), (31, -52.5, 9, 0.55, 0.0))):
        pine(x, y, h, 700 + i, b, az)
    group('sosny2')
    for i, (x, y, h, b, az) in enumerate(((60, -40, 15, 0.4, 0.2), (62.0, 3, 12, 0.45, 0.1), (-60, 6, 14, 0.38, 0.1), (-58, 34, 12, 0.45, 0.0), (-15, -58.5, 10, 0.5, 0.2))):
        pine(x, y, h, 720 + i, b, az)
    group('glazy')
    for i, (x, y, s) in enumerate(((-25, -48, 3.2), (33, -24, 3.4), (-62, -17, 3.0), (47, -56.5, 2.8), (37.5, -63, 2.3), (-34, -47, 2.0), (29.5, -5.0, 2.4))):
        ice_boulder(x, y, s, 740 + i)


# ---------------------------------------------------------------- people: waymarkers and the trapper's cache
def waymarker(x, y, h, seed, lean=(0, 0), r=0.95):
    """An old trail stone: a square slate post, a faded painted band, notches under it, a cap of snow."""
    with place((x, y, 0), rz=0.15 * (seed % 5) - 0.3, rx=lean[0], ry=lean[1]):
        hull('slup', [(sx * k, sy * k * 0.8, z) for sx in (-1, 1) for sy in (-1, 1) for k, z in ((r, -0.8), (r * 0.72, h))])
        a, b = h * 0.70, h * 0.78
        hull('znak', [(sx * k, sy * k * 0.8, z) for sx in (-1, 1) for sy in (-1, 1) for k, z in ((r * 0.83 + 0.06, a), (r * 0.79 + 0.06, b))])
        for k in range(3):        # three claw notches: the trappers' sign for wolves
            boxr('skala3', -0.42 + k * 0.32, -0.28 + k * 0.32, -r * 0.8 * 0.86 - 0.05, -r * 0.5, h * 0.42, h * 0.57)
        hull('snieg', [(sx * q, sy * q * 0.85, z) for sx in (-1, 1) for sy in (-1, 1) for q, z in ((r * 0.86, h - 0.05), (r * 0.5, h + 0.75))])
        rock('snieg', (0.5, 0.2, 0), (r * 2.1, r * 1.7, r * 0.9), seed + 8, 10, flat=0.1)


def cache():
    group('drogowskazy')
    waymarker(-10.5, -61, 11.5, 801, (0.02, 0.05), 1.35)
    waymarker(10.5, -61, 10.5, 802, (-0.03, -0.07), 1.3)
    waymarker(18.5, -43.5, 7.5, 803, (0.08, 0.06))
    waymarker(24.5, -24, 7.0, 804, (-0.05, 0.1))
    waymarker(28.8, 0.4, 7.5, 805, (0.05, -0.08))
    with place((-15.5, -47.5, 0.7), rz=0.5, ry=1.45):      # one lies fallen in the snow
        hull('slup', [(sx * k, sy * k * 0.8, z) for sx in (-1, 1) for sy in (-1, 1) for k, z in ((0.95, -3), (0.7, 4.2))])
        hull('znak', [(sx * k, sy * k * 0.8, z) for sx in (-1, 1) for sy in (-1, 1) for k, z in ((0.84, 1.9), (0.8, 2.9))])
    group('skrytka')
    with place((29.5, -34.5, 0), rz=-0.55):
        # a low lean-to of hides against a rock, half snowed in
        crag(0.5, 4.8, 5.4, 3.4, 6.4, 820, (0, 0), 2)
        sheet = [(-4.6, -1.0, 0.1), (4.4, -1.4, 0.1), (3.9, 3.0, 5.2), (-4.0, 3.0, 5.0)]
        for i in range(3):
            u0, u1 = i / 3, (i + 1) / 3
            q = []
            for u in (u0, u1):
                lo = Vector(sheet[0]).lerp(Vector(sheet[1]), u)
                hi = Vector(sheet[3]).lerp(Vector(sheet[2]), u)
                lo = lo.lerp(hi, 0.45)            # the front is propped open
                q += [lo + Vector((0, -1.6, 0.6)), hi]
            hull(('skora', 'plotno', 'skora')[i], [p + Vector((0, 0, dz)) for p in q for dz in (0, 0.2)])
        for sx in (-4.0, 3.9):
            limb('drewno', (sx, -1.0, -0.4), (sx * 0.98, -0.8, 3.4), 0.2, 0.16, 5)
        hull('snieg', [(x, y, z) for x, y, z in ((-3.8, 1.0, 4.0), (3.6, 1.0, 4.1), (-3.9, 3.4, 5.4), (3.8, 3.4, 5.6), (-2, 2.2, 5.4), (2, 2.4, 5.6))])
        # chest, barrels, rolled hides, a coil of rope
        with place((-1.8, 0.6, 0), rz=0.15):
            boxr('deski', -1.6, 1.6, -0.95, 0.95, 0, 1.5)
            hull('drewno', [(sx * 1.66, sy * k, z) for sx in (-1, 1) for sy in (-1, 1) for k, z in ((1.0, 1.5), (0.95, 1.95), (0.5, 2.3))])
            for sx in (-1.05, 1.05):
                boxr('metal', sx - 0.13, sx + 0.13, -1.05, 1.05, 0, 1.62)
        for bx, by, h in ((1.6, 0.9, 2.7), (3.4, -0.3, 2.3)):
            M = mtx((bx, by, 0))
            hull('deski', [(q * math.cos(a), q * math.sin(a), z) for a in [i * math.pi / 4 for i in range(8)] for q, z in ((0.85, 0), (1.05, h / 2), (0.85, h))], M)
            for z in (0.2, 0.8):
                hull('metal', [(0.98 * math.cos(a), 0.98 * math.sin(a), h * z + dz) for a in [i * math.pi / 4 for i in range(8)] for dz in (-0.12, 0.12)], M)
        for k, (y, z) in enumerate(((-2.0, 0.5), (-3.0, 0.5), (-2.5, 1.35))):
            limb(('futro2', 'skora', 'futro')[k], (-5.6, y, z), (-3.2, y - 0.2, z), 0.52, 0.52, 7)
        for k in range(3):
            cyl('lina', (4.9, -2.3, 0.05 + 0.18 * k), 0.75 - 0.08 * k, 0.18, 8)
        # snowshoes standing in a drift
        for k, (sx, ln) in enumerate(((5.7, 0.15), (6.9, -0.1))):
            with place((sx, 0.3, 1.9), rx=-0.2, ry=ln):
                R0 = [(0.62 * math.sin(a), 0, 1.75 * math.cos(a)) for a in [2 * math.pi * i / 10 for i in range(10)]]
                for i in range(10):
                    beam('drewno', R0[i], R0[(i + 1) % 10], 0.14)
                hull('lina', [(p[0] * 0.86, dy, p[2] * 0.9) for p in R0 for dy in (-0.03, 0.03)])
                for zz in (-0.7, 0.6):
                    boxr('drewno', -0.55, 0.55, -0.07, 0.07, zz - 0.07, zz + 0.07)
        rock('snieg', (6.2, 0.6, 0), (2.0, 1.3, 0.9), 840, 11, flat=0.1)
        rock('snieg', (-5.6, 1.6, 0), (2.4, 2.6, 2.2), 841, 11, flat=0.1)
        # the lantern on a sawn block, still burning
        cyl('drewno', (0.6, -3.6, -0.2), 0.95, 1.6, 7, 0.85)
        with place((0.6, -3.6, 2.15), rz=0.3):
            box('ogien', (0, 0, 0), (0.8, 0.8, 1.1))
            for dx in (-1, 1):
                for dy in (-1, 1):
                    box('metal', (dx * 0.46, dy * 0.46, 0), (0.13, 0.13, 1.25))
            box('metal', (0, 0, -0.67), (1.1, 1.1, 0.18))
            cyl('metal', (0, 0, 0.6), 0.8, 0.5, 4, 0.18, (0, 0, math.pi / 4))
        LIGHTS.append((tuple(XF @ Vector((0.6, -4.9, 3.2))), 700, (1.0, 0.6, 0.28)))


def build_scene():
    wolf()
    glacier()
    ramp()
    dens()
    perch()
    group('kosci')
    gouges('legowiska', (-25, -30, 2.6), (-23.6, -15, 3.4), 4, 3.4, 0.55, 0.17)
    gouges('czatownia', (-25, -30, 2.6), (-41, -33.6, 2.9), 4, 3.0, 0.5, 0.16)
    tracks()
    nature()
    cache()


# ---------------------------------------------------------------- the render's surroundings (not in the GLB)
def figure(x, y, z, yaw):
    with place((x, y, z), rz=yaw):
        boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
        boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
        boxr('c_man2', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
        boxr('c_man2', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
        boxr('c_man2', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
        box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


def beast(x, y, z, yaw, s=1.0, m='c_wolf', m2='c_wolf2', howl=False, lie=False):
    """A wolf's (or the leopard's) silhouette for scale, facing +X before its yaw (render only)."""
    with place((x, y, z), rz=yaw):
        with scaled(s):
            z0 = 1.2 if lie else 2.6
            limb(m, (-2.0, 0, z0 + 0.1), (1.6, 0, z0 + 0.3), 0.75, 1.0, 7)
            limb(m2, (1.0, 0, z0 + 0.1), (2.4, 0, z0 + 1.2), 1.0, 0.7, 7)
            hd = Vector((2.8, 0, z0 + 1.7))
            dr = Vector((0.6, 0, 0.9)) if howl else Vector((1, 0, -0.12))
            blob(m, hd, (0.75, 0.62, 0.62), 5, 12)
            limb(m2, hd, hd + dr.normalized() * 1.7, 0.45, 0.22, 5)
            for sy in (-1, 1):
                b = hd + Vector((-0.25, sy * 0.38, 0.35))
                limb(m, b, b + Vector((-0.6 if howl else -0.1, sy * 0.1, 0.75)), 0.26, 0.0, 4)
                box('c_eye', hd + Vector((0.5, sy * 0.45, 0.2)), (0.16, 0.12, 0.12))
                if not lie:
                    limb(m, (1.4, sy * 0.5, 2.6), (1.5, sy * 0.5, 0), 0.34, 0.2, 5)
                    limb(m, (-1.8, sy * 0.5, 2.6), (-2.1, sy * 0.5, 0), 0.4, 0.2, 5)
            limb(m2, (-2.4, 0, z0 + 0.2), (-4.4, 0.3, z0 - 0.7), 0.42, 0.12, 5)


def context_scene():
    group('ctx')
    rr = random.Random(7)
    boxr('c_snow', -1400, 1400, -1400, 1400, -2.0, -0.03)
    for k in range(60):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(105, 330)
        x, y = d * math.cos(a), d * math.sin(a)
        if y < -50 and abs(x) < 75:
            continue
        rock('c_snow2' if k % 3 == 0 else 'c_snow', (x, y, -1.5), (rr.uniform(16, 34), rr.uniform(12, 26), rr.uniform(3, 8) + max(0, y) * 0.05), 3000 + k, 14, flat=0.05)
    P = [(0, -63), (0, -82), (0, -96)]
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        strip('c_road', [(x0 - 4, y0, 0.0), (x1 - 4, y1, 0.0)], [(x0 + 4, y0, 0.0), (x1 + 4, y1, 0.0)], closed=False)
    strip('c_road', [(-420, -84, 0.01), (420, -92, 0.01)], [(-420, -93, 0.01), (420, -101, 0.01)], closed=False)
    # the ground climbs behind the glacier (the Step), firs of the valley
    hull('c_snow', [(x, y, z) for x in (-420, 420) for y, z in ((62, -2), (330, 24), (330, -2))])
    for k in range(70):
        x, y = rr.uniform(-250, 250), rr.uniform(-230, 190)
        if abs(x) < 82 and y > -110 or -108 < y < -76 or (abs(x) < 70 and y < 0):
            continue
        h = rr.uniform(13, 24)
        zz = max(0, (y - 62) * 0.09)
        limb('kora', (x, y, zz - 1), (x, y, zz + h * 0.4), h * 0.035, h * 0.02, 5)
        for j in range(4):
            t = j / 4
            r = h * 0.28 * (1 - t) + 0.5
            cyl('igly', (x, y, zz + h * (0.15 + 0.7 * t)), r, h * 0.3, 7, 0.0, (0, 0, k + j))
            cyl('c_snow', (x, y, zz + h * (0.2 + 0.7 * t)), r * 0.74, h * 0.26, 7, 0.0, (0, 0, k + j))
    for k in range(18):
        a = 2 * math.pi * k / 18 + rr.uniform(-0.1, 0.1)
        d = rr.uniform(750, 1050)
        x, y = d * math.cos(a), d * math.sin(a)
        h = rr.uniform(170, 330)
        q = h * rr.uniform(0.75, 1.0)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), q, h, 6, 0.0, (0, 0, 0.3 * k))
        cyl('c_farsnow', (x, y, h * 0.6 - 5), q * 0.4 * 1.03, h * 0.4 + 1, 6, 0.0, (0, 0, 0.3 * k))
    figure(1.5, -60, 0, 0.1)
    figure(split(BY) + 1, BY - 1, BZ, 0.4)
    beast(-7, -23, 0, -1.0, 1.15)
    beast(5, -28, 0, -2.0, 1.1, howl=True)
    beast(-11, -33, 0, -0.5, 1.1)
    beast(10, -21, 0, -2.4, 1.0)
    beast(-31, -16, 0, -0.8, 1.05)
    beast(-49, -37, 17.4, -0.5, 1.05, 'c_leo', 'c_leo', lie=True)


SHOTS = [
    ((52.0, -118.0, 31.0), (0.0, -4.0, 22.5), 25, 'PERSP'),       # (1) hero 3/4 from the road, south-east side of the view
    ((-88.0, -98.0, 78.0), (2.0, -4.0, 13.0), 25, 'PERSP'),        # (2) 3/4 game camera from the other side
    ((21.0, -17.0, 7.0), (21.0, 34.0, 13.0), 20, 'PERSP'),         # (3) the split and the bridge
    ((3.0, -92.0, 5.4), (-5.0, 0.0, 25.0), 24, 'PERSP'),           # (4) player eye on the approach
    ((0.0, 3.0, 320.0), (0.0, 3.0, 0.0), 0, 'ORTHO'),              # (5) top-down (check only)
    ((-22.0, -78.0, 34.0), (-22.0, 5.0, 38.0), 40, 'PERSP'),       # (6) the wolf's head (check only)
    ((62.0, -62.0, 42.0), (26.0, 12.0, 17.0), 26, 'PERSP'),        # (7) ramp and cache (check only)
    ((-20.0, -52.0, 12.0), (-42.0, -20.0, 7.0), 24, 'PERSP'),      # (8) dens and perch (check only)
    ((44.0, -54.0, 9.0), (29.0, -37.0, 2.5), 28, 'PERSP'),         # (9) the cache (check only)
]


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
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.3'))
    setup_world()
    for name, en, col, rot in (('sun', 2.3, (1.0, 0.62, 0.44), (60, 0, 48)), ('fill', 0.55, (0.5, 0.62, 1.0), (45, 0, 35))):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        L.data.energy = en
        L.data.color = col
        L.data.angle = 0.05
        L.rotation_euler = Euler([math.radians(a) for a in rot], 'XYZ')
        sc.collection.objects.link(L)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        o.visible_camera = False
        o.visible_glossy = False
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i, (loc, tgt, lens, kind) in enumerate(SHOTS, 1):
        if str(i) not in arg('--shots', '1234'):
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
        sc.render.filepath = os.path.join(OUT, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('dolina_wilkow')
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
    print('LIGHTS', len(LIGHTS), [(tuple(round(c, 1) for c in p), w) for p, w, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    if '--scratch' not in argv:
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
