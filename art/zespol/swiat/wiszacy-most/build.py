"""Wiszacy Most v01 (swiat.wiszacy-most): the Hanging Bridge, the mountain shortcut Mroczny Bor -> Spalone Pustkowia (lvl 45).

A great suspension bridge of whole trunks, planks and thick ropes over the real chasm of the way `wiszacy_most`
(Data/Terrain/Passes: rims 29 studs either side of the stream, 48 deep). At the Duskwood end (-Y) the cables hang from
two leaning trunk towers carved as old forest watchers, among dark spruces, roots, moss and lanterns; at the Ashen
end (+Y) from two leaning basalt spires among scorched rock, embers, charred trees and thorn bushes. The deck's planks
turn from mossy through grey to charred along the crossing. Halfway a rock pinnacle rises out of the stream beside the
deck, with a small fighting plateau, a lookout and two needles. Below: the older bridge torn in two, a wrecked cart on
a ledge. On the Duskwood terrace the toll hut with its invented signs; warning bells, pennants, frayed ropes.

Units: 1 Blender unit = 1 stud. Origin = where the way crosses the stream, at the deck ends' height (world y 45.4).
+Y runs along the way towards Ashen, +X is right of the travel (world: south-east). Blender Z up, the GLB is Y up.
One object per element group (most_<group>), each with its own material slots, object origin = bottom centre; the
1-stud marker cube `world_hanging_bridge_01__ref` sits at the scene origin. The renders' ground is the way's real height
map with the wider terraces proposed in WPISY.md (teren.txt); it is not in the GLB.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 50]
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
REF = 'world_hanging_bridge_01'

PAL = {
    # Duskwood: slate, moss, trunks, needles
    'lupek': '#5C6168', 'lupek2': '#4A5057', 'lupek3': '#72777D', 'mech': '#4E6B3A', 'mech2': '#3C5732',
    'kora': '#43362B', 'kora2': '#58483A', 'rzezba2': '#7A6650',
    'igly': '#24442F', 'igly2': '#203C2A', 'igly3': '#2F5239', 'grzyb': '#C9B793',
    # Ashen: basalt, ash, char, embers
    'bazalt': '#3E3D44', 'bazalt2': '#55535C', 'bazalt3': '#2C2B31', 'popiol': '#8E877F', 
    'wegiel': '#221D1B', 'wegiel2': '#3A312C', 'ciern': '#5E4B3C', 'zar': '#FF5A14',
    # the bridge: planks from mossy to charred, trunks, ropes
    'deski_m': '#5F6146', 'deski': '#75604A', 'deski2': '#64513F', 'deski_p': '#857A6D', 'deski_w': '#4A3D34',
    'belki': '#3B2A1F', 'drewno': '#5A4636', 'lina': '#A8946C', 'lina2': '#7E6C4E',
    # toll hut, cart, bells, pennants
    'dach': '#343B47', 'metal': '#2C2C31', 'mosiadz': '#B08A48', 'ogien': '#FFB35C',
    'plomien': '#FF8A2C', 
    'p_ziel': '#2F6A5E', 'p_nieb': '#3F5F8A', 'p_krem': '#CFC0A0', 'p_rdza': '#B0522E',
    
}
EMIT = {'zar': 2.6, 'ogien': 3.0, 'plomien': 4.0}
ROUGH = {'metal': 0.5, 'mosiadz': 0.35}
METAL = {'metal': 0.5, 'mosiadz': 0.7}
CTX = {'c_ground': '#5F5242', 'c_moss': '#465A36', 'c_slate': '#4E545B', 'c_slate2': '#3F444B', 'c_basalt': '#35343A',
       'c_basalt2': '#2B2A2F', 'c_ash': '#5C5651', 'c_mud': '#3E362C', 'c_water': '#17585F', 'c_man': '#3C4560',
       'c_far': '#3A3F58', 'c_far2': '#4A4258', 'c_volc': '#2E2729', 'c_lava': '#FF6A1F'}
EMIT.update({'c_lava': 3.0})
ROUGH['c_water'] = 0.12
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261223)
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


ALIAS = {'plomien2': 'ogien', 'obrecz': 'metal', 'plotno': 'p_krem', 'worek': 'lina', 'beczka': 'drewno', 'popiol2': 'popiol',
         'dach2': 'lupek2', 'p_ochra': 'mosiadz', 'rzezba': 'wegiel'}   # fewer colours = fewer meshes after the import


def merge(src, m):
    m = ALIAS.get(m, m)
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


# ---------------------------------------------------------------- extra primitives
def poly(m, pts):
    m = ALIAS.get(m, m)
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
        mm = mats(i) if mats else ALIAS.get(m, m)
        b = bmesh.new()
        vs = [b.verts.new(XF @ Vector(p)) for p in (A[i], A[j], B[j], B[i])]
        b.faces.new(vs)
        BMg = BM.setdefault(G, {}).setdefault(mm, bmesh.new())
        mp = {v: BMg.verts.new(v.co) for v in b.verts}
        BMg.faces.new([mp[v] for v in vs])
        b.free()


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


def thorn_bush(c, s, seed):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(7):
        a = rr.uniform(0, 6.28)
        el = rr.uniform(0.5, 1.1)
        L = rr.uniform(1.6, 2.8) * s
        p1 = Vector((x + math.cos(a) * math.cos(el) * L, y + math.sin(a) * math.cos(el) * L, z + math.sin(el) * L))
        limb('wegiel2' if k % 2 else 'ciern', (x, y, z), p1, 0.13 * s, 0.03, 3)
        p2 = p1 + Vector((math.cos(a + 0.8) * 0.9 * s, math.sin(a + 0.8) * 0.9 * s, 0.4 * s))
        beam('ciern', p1, p2, 0.08)

# ---------------------------------------------------------------- the bridge's curves and the chasm
SPAN = 31.0                 # the deck hangs between y -31 and +31 (Passes `bridge`, 62 studs)
SAG = 3.6
HALF = 7.0                  # half of the deck
P = (21.5, 2.5)             # the pinnacle
PLAT = -3.55                # its plateau, level with the deck's middle


def deck_z(y):
    u = min(1.0, max(0.0, (y + SPAN) / (2 * SPAN)))
    return -SAG * 4 * u * (1 - u)


def deck_slope(y):
    return math.atan((deck_z(y + 0.1) - deck_z(y - 0.1)) / 0.2) if abs(y) < SPAN else 0.0


def rim(x, s):
    """y of the rim (s -1 Duskwood, +1 Ashen): the stream runs askew to the way."""
    return 0.14 * x + s * 29.6


def face(x, s, z):
    """y of the chasm's wall at height z (< 0) under the rim."""
    return 0.14 * x + s * (29.6 + z / 2.5)


def land(y):
    """0 at the Duskwood end, 1 at the Ashen end."""
    return min(1.0, max(0.0, (y + 40) / 80))


def rope(m, pts, r, n=4, caps=False):
    """A tube through the points."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((0, 1, 0))
        a = t.cross(up).normalized()
        b = a.cross(t).normalized()
        rings.append([p + (a * math.cos(2 * math.pi * (k + 0.5) / n) + b * math.sin(2 * math.pi * (k + 0.5) / n)) * r
                      for k in range(n)])
    for A, B in zip(rings[:-1], rings[1:]):
        strip(m, A, B)
    if caps:
        poly(m, list(reversed(rings[0])))
        poly(m, rings[-1])


def sagged(a, b, sag, n=4):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def coil(m, c, r, turns, rr=0.35, dz=0.62, n=9, M=None):
    """Rope wound round a trunk: stacked rings."""
    M = M or Matrix.Identity(4)
    if r < 1:       # a thin lashing: one ring
        h = dz * turns
        hull(m, [(c[0] + (r + rr * .7) * math.cos(6.283 * k / 6), c[1] + (r + rr * .7) * math.sin(6.283 * k / 6), c[2] + d) for k in range(6) for d in (-h / 2, h / 2)], M)
        return
    for t in range(turns):
        z = c[2] + t * dz
        rings = [[M @ Vector((c[0] + (r + dr) * math.cos(6.283 * k / n), c[1] + (r + dr) * math.sin(6.283 * k / n), z + h)) for k in range(n)]
                 for dr, h in ((-.1, -rr), (rr, 0.0), (-.1, rr))]
        strip(m, rings[1], rings[0])
        strip(m, rings[2], rings[1])


def frayed(m, p, d, s=1.0, seed=0):
    """A rope's torn end: a fan of loose strands."""
    rr = random.Random(seed)
    p, d = Vector(p), Vector(d).normalized()
    for _ in range(5):
        q = p + (d + Vector((rr.uniform(-.5, .5), rr.uniform(-.5, .5), rr.uniform(-.5, .2)))) * 1.3 * s
        beam(m, p, q, 0.1 * s)


def loft(m, rings):
    """Convex slices between successive rings of points: a rough column of rock."""
    for i, (A, B) in enumerate(zip(rings[:-1], rings[1:])):
        hull(m[i % len(m)] if isinstance(m, (list, tuple)) else m, list(A) + list(B))


def crag(m, c, r, h, lean, seed, n=6, steps=3, top=0.25):
    """A leaning crag: slices narrowing upward, each turned a little."""
    rr = random.Random(seed)
    rings = []
    for i in range(steps + 1):
        t = i / steps
        k = (1 - t) * 1.0 + t * top
        a0 = rr.uniform(0, 6.28)
        rings.append([(c[0] + lean[0] * t * t + r * k * rr.uniform(.8, 1.1) * math.cos(a0 + 6.283 * j / n),
                       c[1] + lean[1] * t * t + r * k * rr.uniform(.8, 1.1) * math.sin(a0 + 6.283 * j / n),
                       c[2] + h * t + (rr.uniform(-.05, .05) * h if 0 < i else 0)) for j in range(n)])
    loft(m, rings)


# ---------------------------------------------------------------- Duskwood's trunk towers
# base, lean (rx tips it back from the chasm, ry outwards), height of the trunk, height of the cable's saddle
TOWERS = {-1: ((-15.5, -39.5, -1.0), 0.13, -0.05, 55.0, 45.0), 1: ((15.5, -39.0, -1.0), 0.12, 0.07, 50.0, 42.0)}
SPIRES = {-1: ((-15.5, 39.5, -1.0), -0.12, -0.06, 57.0, 43.0), 1: ((15.5, 40.0, -1.0), -0.13, 0.06, 61.0, 46.0)}


def saddle(tab, s):
    c, rx, ry, h, hs = tab[s]
    return mtx(c, (rx, ry, 0)) @ Vector((0, 0, hs))


def watcher_face(z, w):
    """A carved forest watcher looking down the road (-Y): heavy brow, long nose, hollow eyes, a beard of grooves."""
    f = -w
    hull('rzezba2', [(sx * w * .8, f + .5, z + 4.6) for sx in (-1, 1)] + [(sx * w * .72, f - .9, z + 3.9) for sx in (-1, 1)] +
         [(sx * w * .2, f - 1.2, z + 3.2) for sx in (-1, 1)] + [(sx * w * .8, f + .5, z + 3.3) for sx in (-1, 1)])
    hull('rzezba2', [(-.35, f - .5, z + 3.6), (.35, f - .5, z + 3.6), (-.8, f - 1.5, z + .4), (.8, f - 1.5, z + .4),
                     (-.8, f + .4, z), (.8, f + .4, z), (-.35, f + .4, z + 3.6), (.35, f + .4, z + 3.6)])
    for sx in (-1, 1):
        hull('rzezba', [(sx * w * a, f + b, z + c) for a, c in ((.2, 2.3), (.66, 2.6), (.66, 3.4), (.2, 3.3)) for b in (-.12, .9)])
        # cheek and the long moustache of bark
        hull('rzezba2', [(sx * w * a, f + b, z + c) for a, c, b in ((.25, 1.7, -.7), (.7, 1.9, -.2), (.75, .6, -.1), (.3, .2, -.7),
                                                                   (.25, 1.7, .8), (.7, 1.9, .8), (.75, .6, .8), (.3, .2, .8))])
    # the beard: broad strands side by side, longest in the middle, falling from under the nose
    for k in range(7):
        x = (k - 3) * w * .235
        L = 7.4 - abs(k - 3) * 1.5
        d = .75 - abs(k - 3) * .14 + (.14 if k % 2 else 0)
        hull('rzezba2' if k % 2 else 'drewno', [(x + e * .5, f + b, z + .5) for e in (-1, 1) for b in (-d, .7)] +
             [(x + e * .46, f + b, z + .3 - L * .6) for e in (-1, 1) for b in (-d - .15, .7)] + [(x * .9, f + b, z + .3 - L) for b in (-d + .2, .7)])


def towers():
    global G
    G = 'wieze_boru'
    for s, (c, rx, ry, H, hs) in TOWERS.items():
        rr = random.Random(40 + s)
        with place(c, rx=rx, ry=ry):
            # the great trunk in four lengths, slightly turned
            zs = [0, 9, 22, 36, H - 5]
            rs = [5.6, 4.5, 4.0, 3.5, 3.0]
            for i in range(4):
                limb('kora' if i % 2 else 'kora2', (0, 0, zs[i] - .1), (0, 0, zs[i + 1]), rs[i], rs[i + 1] * 1.03, 10)
            # torn crown: splinters
            for k in range(8):
                a = 6.283 * k / 8 + .2
                L = rr.uniform(2.5, 7.5)
                limb('kora' if k % 2 else 'drewno', (2.1 * math.cos(a), 2.1 * math.sin(a), H - 6), (2.5 * math.cos(a), 2.5 * math.sin(a), H - 5 + L), 1.15, 0.12, 5)
            # two lesser trunks lashed to its sides
            for k, (a, L, r) in enumerate(((.5, 37, 1.9), (2.75, 31, 1.7), (1.65, 41, 1.6))):
                x, y = 5.2 * math.cos(a), 5.0 * math.sin(a)
                x2, y2 = 4.3 * math.cos(a + .1), 4.1 * math.sin(a + .1)
                limb('kora2' if k % 2 else 'drewno', (x * 1.2, y * 1.2, -.5), (x2, y2, L), r, r * .75, 7)
                limb('rzezba2', (x2, y2, L), (x2 * 1.0, y2 * 1.0, L + .25), r * .62, r * .55, 7)
            for z, r, t in ((5.2, 5.6, 2), (28.5, 5.0, 3), (hs - 1.2, 3.9, 5)):
                coil('lina' if t != 2 else 'lina2', (0, .4 if z < 30 else 0, z), r + (0.6 if z < 30 else 0), t, .42, .74, 10)
            watcher_face(17.0, 3.9)
            # carved bands: invented leaf-and-wave notches
            for k in range(9):
                a = -math.pi / 2 + (k - 4) * .34
                r = 3.62
                with place((r * math.cos(a), r * math.sin(a), 35.0), rz=a + math.pi / 2):
                    hull('rzezba2' if k % 2 else 'rzezba', [(-.5, -.22, -1.1), (.5, -.22, -1.1), (0, -.22, 1.2), (-.5, .4, -1.1), (.5, .4, -1.1), (0, .4, 1.2)])
            # shelves of bracket fungus and moss on the weather side
            for k in range(6):
                a = rr.uniform(.2, 2.9)
                z = rr.uniform(6, 33)
                r = 5.2 - z * .045
                blob('grzyb' if k % 3 == 0 else 'mech', (r * math.cos(a), r * math.sin(a), z), (1.5, 1.3, .4), 60 + k, 9)
        # roots gripping the terrace and the rim
        for k in range(8):
            a = 6.283 * k / 8 + rr.uniform(-.2, .2)
            L = rr.uniform(6, 10)
            p0 = Vector((c[0] + 3.4 * math.cos(a), c[1] + 3.4 * math.sin(a), 2.6))
            p1 = Vector((c[0] + 6.2 * math.cos(a), c[1] + 6.2 * math.sin(a), .5))
            p2 = Vector((c[0] + L * math.cos(a + .2), c[1] + L * math.sin(a + .2), -.6))
            if abs(p2.x) < 8.2:       # the road stays clear
                p2.x = math.copysign(8.6, c[0])
                p1.x = math.copysign(max(9.4, abs(p1.x)), c[0])
            limb('kora2', p0, p1, 1.5, .95, 6)
            if p2.y > rim(p2.x, -1) - 2:   # over the edge and down the wall
                y1 = rim(p2.x, -1) + .2
                p2 = Vector((p2.x, y1, .1))
                p3 = Vector((p2.x + rr.uniform(-1, 1), face(p2.x, -1, -9) + .5, -9))
                limb('kora2', p1, p2, .95, .7, 6)
                limb('kora', p2, p3, .7, .3, 5)
                limb('kora', p3, p3 + Vector((rr.uniform(-1.5, 1.5), 2.6, -7)), .3, .06, 4)
            else:
                limb('kora2', p1, p2, .95, .3, 6)
        blob('mech', (c[0] + s * 4.0, c[1] - 3.5, .3), (4.2, 3.4, .8), 71 + s, 12)


def spires():
    global G
    G = 'iglice_pustkowi'
    for s, (c, rx, ry, H, hs) in SPIRES.items():
        rr = random.Random(50 + s)
        with place(c, rx=rx, ry=ry):
            # a sheaf of basalt columns, the tallest in the middle, tops broken askew
            cols = [(0, 0, 3.2, H)]
            for k in range(6):
                a = 6.283 * k / 6 + .3 * s
                cols.append((3.6 * math.cos(a), 3.6 * math.sin(a), rr.uniform(1.9, 2.5), H * (.86 if k % 2 else .78) * rr.uniform(.82, 1.05)))
            for k in range(9):
                a = 6.283 * k / 9 + .1
                cols.append((6.1 * math.cos(a) * .92, 6.1 * math.sin(a) * .92, rr.uniform(1.5, 2.1), H * rr.uniform(.16, .5)))
            for k, (x, y, r, h) in enumerate(cols):
                m = ('bazalt', 'bazalt2', 'bazalt3', 'bazalt')[k % 4]
                tx, ty = rr.uniform(-.5, .5), rr.uniform(-.5, .5)
                pts = []
                for j in range(6):
                    a = 6.283 * j / 6 + .1 * k
                    px, py = math.cos(a), math.sin(a)
                    pts.append((x + r * 1.08 * px, y + r * 1.08 * py, -1))
                    pts.append((x + r * .86 * px, y + r * .86 * py, h + (px * tx + py * ty) * r * 1.6))
                hull(m, pts)
                if 6 < k < 13:      # ash settled on the low tops
                    hull('popiol', [(x + r * .7 * math.cos(q), y + r * .7 * math.sin(q), h + (math.cos(q) * tx + math.sin(q) * ty) * r * 1.3 + d)
                                    for q in (0, 1.05, 2.1, 3.14, 4.2, 5.24) for d in (0, .3)])
            for z, r, t in ((hs - 1.2, 5.9 if hs < H * .7 else 5.5, 5), (24, 6.2, 3)):
                coil('lina', (0, 0, z), r, t, .42, .74, 12)
            # embers glowing in the clefts at the foot
            for k in range(7):
                a = 6.283 * k / 7 + .5
                beam('zar', (6.9 * math.cos(a), 6.9 * math.sin(a), .4), (6.2 * math.cos(a + .06), 6.2 * math.sin(a + .06), rr.uniform(3, 8)), .3, .22)
        for k in range(7):
            a = 6.283 * k / 7
            x, y = c[0] + 8.0 * math.cos(a), c[1] + 7.5 * math.sin(a)
            if abs(x) < 10.2:
                continue
            rock('bazalt3' if k % 2 else 'bazalt2', (x, y, .3), (rr.uniform(1.4, 2.6), rr.uniform(1.3, 2.2), rr.uniform(1, 2.2)), 90 + k + s, 9)
        LIGHTS.append(((c[0] - s * 5.5, c[1] - 5, 3.0), 130, (1.0, .42, .16)))


# ---------------------------------------------------------------- deck
def deck():
    global G
    G = 'poklad'
    rr = random.Random(7)

    def plank_mat(y):
        t = land(y) + rr.uniform(-.13, .13)
        if t < .28:
            return ('deski_m', 'deski2', 'deski_m')[rr.randrange(3)]
        if t < .62:
            return ('deski', 'deski2', 'deski_p')[rr.randrange(3)]
        return ('deski_w', 'deski_p', 'wegiel2', 'deski_w')[rr.randrange(4)]
    n = 34
    for i in range(n):
        y = -SPAN + 2 * SPAN * (i + .5) / n
        z = deck_z(y) - .25
        a, b = -HALF - rr.uniform(.0, .8), HALF + rr.uniform(.0, .8)
        if i in (7, 21, 27):          # a plank broken off past the rail
            a = -HALF + 1.0
        if P[1] - 11 < y < P[1] + 9:
            b = HALF + .9
        rot = (deck_slope(y), rr.uniform(-.008, .008), rr.uniform(-.02, .02))
        box(plank_mat(y), ((a + b) / 2, y, z), (b - a, 2 * SPAN / n - .14, .5), rot)
        if land(y) < .4 and i % 2 == 0:
            sx = rr.choice((-1, 1))
            blob('mech', (sx * rr.uniform(5.2, 6.6), y, z + .22), (1.4, .9, .16), 200 + i, 8)
        if land(y) > .72 and i % 3 == 0:
            sx = rr.choice((-1, 1))
            box('zar', (sx * (HALF - .1), y + .8, z + .12), (1.5, .14, .3), rot)
    # the landings on both terraces, a sill trunk under each end of the span
    for s in (-1, 1):
        for i in range(7):
            y = s * (SPAN + .9 + i * 1.75)
            w = rr.uniform(6.7, 7.5)
            box(plank_mat(y), (rr.uniform(-.2, .2), y, -.2), (2 * w, 1.6, .5), (0, 0, rr.uniform(-.02, .02)))
        limb('belki', (-9.6, s * (SPAN + .1), -1.0), (9.6, s * (SPAN + .1), -1.0), .95, .85, 8)
        limb('belki', (-9.2, s * (SPAN - 1.6), -2.0), (9.0, s * (SPAN - 1.6), -2.0), .9, .95, 8)
    # three whole trunks under the planks, cross trunks sticking out where the suspender ropes tie
    ys = [-SPAN + 2 * SPAN * i / 8 for i in range(9)]
    for x in (-4.9, 0.1, 4.8):
        for i in range(8):
            m = 'kora2' if land(ys[i]) < .45 else ('drewno' if land(ys[i]) < .65 else 'wegiel2')
            limb(m, (x, ys[i] - .3, deck_z(ys[i]) - 1.35), (x + .1, ys[i + 1] + .3, deck_z(ys[i + 1]) - 1.35), .82, .74, 7)
    for y in CROSS:
        limb('belki' if land(y) < .6 else 'wegiel', (-8.9, y, deck_z(y) - .95), (8.9 if not on_plateau(y) else 7.6, y, deck_z(y) - .95), .5, .46, 6)


CROSS = [-26.5 + 5.3 * i for i in range(11)]


def on_plateau(y):
    return P[1] - 9.5 < y < P[1] + 8.5


# ---------------------------------------------------------------- cables, suspenders, rails, nets, stays, pennants
CABLE_MID = 3.6


def cable_pt(sx, y):
    s = -1 if y < 0 else 1
    T = saddle(TOWERS if s < 0 else SPIRES, sx)
    q = y / T.y
    return Vector((sx * 8.3 + (T.x - sx * 8.3) * q * q, y, CABLE_MID + (T.z - CABLE_MID) * q * q))


def ropes():
    global G
    G = 'liny'
    rr = random.Random(13)
    for sx in (-1, 1):
        ya, yb = saddle(TOWERS, sx).y, saddle(SPIRES, sx).y
        pts = [cable_pt(sx, ya + (yb - ya) * i / 26) for i in range(27)]
        rope('lina', pts, .5, 6)
        for y in CROSS:
            if sx > 0 and on_plateau(y):
                continue
            top = cable_pt(sx, y)
            bot = Vector((sx * 8.2, y, deck_z(y) - .9))
            rope('lina2', [top, bot], .17, 3)
        # back stays to boulder anchors on the terraces
        for tab, s in ((TOWERS, -1), (SPIRES, 1)):
            T = saddle(tab, sx)
            A = Vector((sx * 23.5, s * 63.0, 1.6))
            rope('lina', sagged(T, A, 1.6, 7), .42, 6)
            rope('lina2', sagged(T - Vector((0, 0, 2.2)), A + Vector((sx * 1.8, -s * 3.0, -.4)), 2.2, 6), .22, 4)
            coil('lina2', (A.x, A.y, .7), 2.0, 2, .35, .7, 8)
    # rails: posts leaning out, three ropes and a zigzag net on each side; open to the pinnacle's plateau
    for sx in (-1, 1):
        ys = [-38.0, -31.0] + [-31 + 5.17 * i for i in range(1, 12)] + [31.0, 38.0]
        for i, y in enumerate(ys):
            if sx > 0 and P[1] - 8.6 < y < P[1] + 7.6:
                continue
            z = deck_z(y)
            m = 'belki' if land(y) < .62 else 'wegiel2'
            limb(m, (sx * 7.35, y, z - .9), (sx * 7.95, y, z + 4.35), .34, .27, 5)
            coil('lina', (sx * 7.93, y, z + 4.15), .3, 1, .24, .3, 6)
        for i in range(len(ys) - 1):
            a, b = ys[i], ys[i + 1]
            if sx > 0 and not (b <= P[1] - 6 or a >= P[1] + 5):
                continue
            za, zb = deck_z(a), deck_z(b)

            def at(t, h):
                y = a + (b - a) * t
                return Vector((sx * (7.35 + .13 * h), y, za + (zb - za) * t + h - .35 * 4 * t * (1 - t)))
            for h, r in ((4.2, .2), (2.7, .14), (1.2, .14)):
                rope('lina' if h > 4 else 'lina2', [at(t, h) for t in (0, .5, 1)], r, 4 if h > 4 else 3)
            zig = [at(k / 5, .45 if k % 2 else 4.0) for k in range(6)]
            rope('lina2', zig, .075, 3)
    # frayed ends hanging from the cables and rails
    for k, (sx, y) in enumerate(((-1, -17), (1, 21), (-1, 13), (-1, 27), (1, -22))):
        p = cable_pt(sx, y)
        q = p + Vector((sx * .3, rr.uniform(-.5, .5), -rr.uniform(4, 8)))
        rope('lina2', [p, p.lerp(q, .5) + Vector((sx * .25, 0, 0)), q], .13, 4)
        frayed('lina2', q, (0, 0, -1), 1.0, k)
    G = 'proporce'
    cols = ('p_ziel', 'p_nieb', 'p_krem', 'p_ziel', 'p_krem', 'p_ochra', 'p_rdza', 'p_ochra', 'p_rdza')
    for sx in (-1, 1):
        for i in range(24):
            y = -39 + 78 * (i + .5) / 24
            if abs(y) < 7:
                continue
            p = cable_pt(sx, y)
            t = cable_pt(sx, y + .5) - p
            t.normalize()
            m = cols[min(8, max(0, int(land(y) * 8.99) + (i % 3) - 1))]
            L = rr.uniform(2.6, 3.4)
            sway = rr.uniform(.2, .7)
            c = p - Vector((0, 0, .45))
            tip = c + Vector((sx * sway, 0, -L))
            pts = [c - t * .95, c + t * .95, tip + Vector((0, .3, 0)) * (i % 2)]
            hull(m, [q + Vector((d, 0, 0)) for q in pts for d in (-.05, .05)])


# ---------------------------------------------------------------- the pinnacle
def pinnacle():
    global G
    G = 'iglica'
    rr = random.Random(21)
    prof = [(-51.5, 9.5, 7.6), (-42, 8.0, 7.2), (-32, 7.6, 6.6), (-22, 8.6, 7.6), (-13, 11.0, 9.6), (-7.5, 13.2, 12.0), (-4.2, 13.8, 12.8)]
    rings = []
    for z, a, b in prof:
        rings.append([(P[0] + a * rr.uniform(.88, 1.07) * math.cos(t), P[1] + b * rr.uniform(.88, 1.07) * math.sin(t),
                       z + (rr.uniform(-1.2, 1.2) if -50 < z < -8 else 0))
                      for t in [6.283 * k / 11 + rr.uniform(-.12, .12) for k in range(11)]])
    loft(('lupek2', 'lupek', 'lupek2', 'bazalt2', 'lupek'), rings)
    # ribs up its sides: slate and moss towards Duskwood, basalt columns and ash towards Ashen
    for k in range(17):
        a = 6.283 * k / 17
        ca, sa = math.cos(a), math.sin(a)
        dusk = sa < .1
        z1 = rr.uniform(-22, -8)
        r1 = rr.uniform(1.7, 3.1)
        if dusk:
            crag(('lupek', 'lupek2', 'lupek3'), (P[0] + 8.6 * ca, P[1] + 7.4 * sa, -51), r1 * 1.25, 51 + z1, (2.4 * ca, 2.2 * sa), 300 + k, 6, 3, .55)
            if k % 2:
                blob('mech', (P[0] + 11 * ca, P[1] + 9.8 * sa, z1 + .6), (2.0, 1.8, .7), 320 + k, 8)
        else:
            x, y = P[0] + 8.6 * ca, P[1] + 7.4 * sa
            limb('bazalt' if k % 2 else 'bazalt3', (x, y, -51), (x + 2.4 * ca, y + 2.2 * sa, z1), r1 * 1.1, r1 * .85, 6)
            if k % 2:
                hull('popiol', [(x + 2.4 * ca + r1 * .7 * math.cos(q), y + 2.2 * sa + r1 * .7 * math.sin(q), z1 + d) for q in (0, 1.25, 2.5, 3.8, 5) for d in (0, .35)])
    # the plateau: a flat cap with worn flags, open to the deck on its west side
    cap = [(P[0] + 13.9 * rr.uniform(.95, 1.03) * math.cos(6.283 * k / 14), P[1] + 12.8 * rr.uniform(.95, 1.03) * math.sin(6.283 * k / 14)) for k in range(14)]
    hull('lupek3', [(x, y, PLAT) for x, y in cap] + [(P[0] + (x - P[0]) * 1.02, P[1] + (y - P[1]) * 1.02, PLAT - 1.6) for x, y in cap])
    for k in range(16):
        a = rr.uniform(0, 6.283)
        d = 9.5 * math.sqrt(rr.random())
        x, y = P[0] + d * math.cos(a), P[1] + d * math.sin(a)
        r = rr.uniform(1.3, 2.3)
        m = ('lupek', 'lupek2', 'mech2')[k % 3] if y < P[1] else ('bazalt2', 'popiol2', 'bazalt')[k % 3]
        hull(m, [(x + r * rr.uniform(.8, 1.1) * math.cos(6.283 * j / 6), y + r * rr.uniform(.8, 1.1) * math.sin(6.283 * j / 6), PLAT + dz)
                 for j in range(6) for dz in (-.2, .05 + .012 * (k % 4))])
    # plank apron from the deck
    for i in range(5):
        box('deski' if i % 2 else 'deski_p', (8.6 + i * 1.35, P[1] - .5, PLAT + .02), (1.25, rr.uniform(12.5, 14), .28), (0, 0, rr.uniform(-.03, .03)))
    # rim stones and a rope between them
    prev = None
    for k in range(12):
        a = math.radians(-128 + k * 23.4)
        x, y = P[0] + 12.6 * math.cos(a), P[1] + 11.6 * math.sin(a)
        if math.radians(-72) < a < math.radians(5):
            prev = None
            continue
        rock(('lupek2', 'lupek') [k % 2] if a < 0 else ('bazalt', 'bazalt3')[k % 2], (x, y, PLAT + .5), (1.7, 1.5, rr.uniform(1.5, 2.6)), 340 + k, 9)
        q = Vector((x, y, PLAT + 2.1))
        if prev:
            rope('lina2', sagged(prev, q, .5, 3), .17, 4)
        prev = q
    # the needles: two great leaning spikes behind the plateau
    crag(('bazalt', 'bazalt2', 'bazalt'), (P[0] + 11.0, P[1] + 9.2, -9), 5.2, 41, (6.0, 2.0), 351, 8, 6, .1)
    crag(('bazalt3', 'bazalt2'), (P[0] + 4.6, P[1] + 12.2, -9), 3.2, 22, (1.5, 2.6), 352, 7, 4, .15)
    crag(('lupek2', 'lupek'), (P[0] + 16.0, P[1] + 3.6, -10), 3.6, 24, (4.2, .6), 353, 7, 4, .18)
    # the lookout on its horn of rock, stone steps along the south-east rim
    LX, LY, LZ = P[0] + 13.2, P[1] - 5.5, 2.6
    crag(('lupek2', 'lupek', 'lupek3'), (LX - 2.6, LY + 1.0, -30), 5.0, 32.0, (2.6, -1.0), 354, 8, 4, .92)
    n = 9
    for i in range(n):
        t = (i + .5) / n
        x = P[0] - 1.5 + (LX - 3.6 - P[0] + 1.5) * t
        y = P[1] - 10.4 + 4.2 * t * t
        z = PLAT + (LZ - PLAT) * (i + 1) / n
        box('lupek3' if i % 2 else 'lupek', (x, y, (z + PLAT - 1.2) / 2), (1.5, 4.2, z - PLAT + 1.2), (0, 0, .3 * t))
    for i in range(7):
        w = math.sqrt(max(.1, 1 - ((i - 3) / 3.9) ** 2)) * 4.6
        box('deski' if i % 2 else 'deski2', (LX - 3.6 + i * 1.22, LY, LZ + .15), (1.12, 2 * w, .34), (0, 0, .02 * (i % 3 - 1)))
    prev = None
    for k in range(7):
        a = math.radians(-112 + k * 34)
        x, y = LX + 4.6 * math.cos(a), LY + 4.6 * math.sin(a)
        limb('belki', (x, y, LZ - .6), (LX + 5.0 * math.cos(a), LY + 5.0 * math.sin(a), LZ + 3.9), .3, .24, 6)
        q1, q2 = Vector((LX + 4.98 * math.cos(a), LY + 4.98 * math.sin(a), LZ + 3.7)), Vector((LX + 4.8 * math.cos(a), LY + 4.8 * math.sin(a), LZ + 2.0))
        if prev:
            rope('lina', sagged(prev[0], q1, .3, 3), .17, 4)
            rope('lina2', sagged(prev[1], q2, .3, 3), .13, 4)
        prev = (q1, q2)
    # the watch fire: an iron bowl on a stone drum
    cyl('lupek2', (LX + 1.6, LY + 1.2, LZ + .3), 1.0, 1.7, 7, .8)
    cyl('metal', (LX + 1.6, LY + 1.2, LZ + 2.0), .8, .7, 7, 1.25)
    flame((LX + 1.6, LY + 1.2, LZ + 2.6), 1.4)
    LIGHTS.append(((LX + 1.6, LY + 1.2, LZ + 4.2), 700, (1.0, .56, .26)))
    post_lantern(P[0] - 9.0, P[1] + 8.6, PLAT)
    # a traveller's halt by the needles: bedroll, sacks, a cold ring of stones
    x, y = P[0] + 5.5, P[1] + 7.0
    for k in range(7):
        a = 6.283 * k / 7
        rock('lupek2', (x - 6 + 1.3 * math.cos(a), y - .3 + 1.3 * math.sin(a), PLAT + .2), (.5, .45, .4), 370 + k, 7)
    cyl('wegiel', (x - 6, y - .3, PLAT + .02), .9, .2, 6, .6)
    sack((x, y, PLAT), .85, (0, 0, .4), 5)
    cyl('p_nieb', (x + 2.6, y - 2.4, PLAT + .5), .5, 2.6, 7, None, (math.pi / 2, 0, .8))


def post_lantern(x, y, z, h=5.0, m='belki', s=1.15):
    """A lantern standing on top of a stout post (nothing hangs)."""
    limb(m, (x, y, z - .8), (x, y, z + h), .42, .32, 6)
    coil('lina2', (x, y, z + h * .6), .38, 2, .14, .3, 6)
    cyl('metal', (x, y, z + h - .1), .5, .25, 6, .72)
    lantern((x, y, z + h + .75 * s), s)


# ---------------------------------------------------------------- the old bridge, torn in two
def old_plank(c, L, rot, m):
    box(m, c, (L, 1.35, .34), rot)


def old_bridge():
    global G
    G = 'stary_most'
    rr = random.Random(31)
    X = -27.0
    for s, mats in ((-1, ('deski_m', 'deski2', 'kora2')), (1, ('deski_w', 'wegiel2', 'wegiel'))):
        y0 = rim(X, s)
        depth = 34 if s < 0 else 25
        # broken posts on the rim
        for x in (X - 3.6, X + 3.6):
            limb(mats[2], (x, y0 + s * 2.2, -1.4), (x + rr.uniform(-.6, .6), y0 + s * 3.6, rr.uniform(3.6, 5.6)), .85, .6, 7)
            coil('lina2', (x, y0 + s * 2.6, 1.0), .85, 2, .25, .45, 7)
            pts = [(x, y0 + s * 2.6, 1.2), (x, y0 - s * .5, .1)]
            for i in range(1, 7):
                z = -depth * i / 6
                pts.append((x + math.sin(i) * .35, face(x, s, z) - s * (1.3 + .25 * i), z))
            rope('lina2', pts, .3, 5)
            frayed('lina2', pts[-1], (0, -s * .3, -1), 1.5, int(x) + s)
        # planks still tied between them, slumped against the wall
        n = int(depth / 1.75)
        for i in range(n):
            z = -1.2 - i * 1.75
            if i % 6 == 4 or (i > 9 and i % 4 == 1):
                continue
            y = face(X, s, z) - s * (1.4 + .04 * -z)
            old_plank((X + rr.uniform(-.3, .3), y, z), rr.uniform(7.4, 8.6), (s * -1.19, rr.uniform(-.14, .14) * (1 + i * .12), rr.uniform(-.06, .06)), mats[i % 2])
        # the last one dangles by one end
        old_plank((X + 2.4, face(X, s, -depth) - s * 3.0, -depth - 2.6), 7.0, (.3, 1.25, .2), mats[0])
    # two ropes still reach across, a few planks caught on them
    A, B = (X - 3.2, rim(X, -1) - 2.4, 1.4), (X - 3.0, rim(X, 1) + 2.4, 1.4)
    C, D = (X + 3.2, rim(X, -1) - 2.4, 1.0), (X + 3.0, rim(X, 1) + 2.4, 1.0)
    pa, pb = sagged(A, B, 15.5, 16), sagged(C, D, 17.5, 16)
    rope('lina2', pa, .3, 5)
    rope('lina2', pb[:11], .3, 5)       # snapped past the middle
    frayed('lina2', pb[10], (0, 1, -.6), 1.6, 77)
    rope('lina2', [pb[15], pb[14] + Vector((0, 1.5, -4)), pb[14] + Vector((.4, 2.6, -10))], .3, 5)
    frayed('lina2', pb[14] + Vector((.4, 2.6, -10)), (0, 0, -1), 1.6, 78)
    for i in (3, 4, 6, 7, 8):
        a, b = pa[i], pb[i]
        c = (a + b) / 2
        sl = math.atan2(b.z - a.z, b.x - a.x)
        old_plank((c.x, c.y, c.z + .2), 7.4, (math.atan2((pa[i + 1] - pa[i - 1]).z, (pa[i + 1] - pa[i - 1]).y), -sl, rr.uniform(-.1, .1)), 'deski2' if i < 6 else 'deski_p')


# ---------------------------------------------------------------- the cart on its ledge
def cart_ledge():
    global G
    G = 'woz'
    X, Z = -13.0, -17.0
    y = face(X, 1, Z)
    rr = random.Random(61)
    for k, (dx, r, h) in enumerate(((-6.5, 3.6, 12), (-1.5, 4.6, 17), (4.0, 4.2, 14), (8.0, 3.0, 9))):
        ring = lambda q, z: [(X + dx + r * q * math.cos(6.283 * j / 7), y - 3.2 + (r + 1.4) * q * math.sin(6.283 * j / 7), z) for j in range(7)]
        hull(('bazalt', 'bazalt2')[k % 2], ring(1.0, Z - .1 * (k % 2)) + ring(1.05, Z - 2) + [(X + dx, y + 1, Z - h), (X + dx + 1, y + 4, Z - h * .8)])
    for k in range(4):
        blob('popiol', (X - 5 + k * 3.6, y - 1.5 + rr.uniform(-1, 1), Z + .1), (2.4, 1.8, .35), 400 + k, 9)
    with place((X - .5, y - 3.8, Z + 1.7), rz=.5, rx=.10, ry=.42):
        boxr('drewno', -4.2, 4.2, -2.1, 2.1, -.25, .1)
        for sy in (-1, 1):
            for j in range(2):
                boxr('deski' if j else 'deski2', -4.2 + j * .4, 4.2 - j * 1.6, sy * 2.1 - .13, sy * 2.1 + .13, .2 + j * 1.0, 1.1 + j * 1.0)
        boxr('deski2', -4.3, -4.05, -2.1, 2.1, .1, 1.9)
        limb('drewno', (4.0, -.8, -.2), (8.2, -1.0, -.4), .22, .18, 5)
        limb('drewno', (4.0, .8, -.2), (6.0, 1.0, .4), .22, .1, 5)
        limb('belki', (-2.4, -2.9, -.6), (-2.4, 2.9, -.6), .24, .24, 6)
        wheel((-2.4, -2.7, -.6), 1.9, (math.pi / 2, .2, 0))
        wheel((-2.4, 2.7, -.6), 1.9, (math.pi / 2, .5, 0), broken=3)
        # torn cover sliding off
        strip('plotno', [(-3.8, -2.3, 2.2), (-1.8, -2.4, 3.2), (.6, -2.5, 2.6), (2.2, -2.5, 1.2)],
              [(-3.6, 2.4, 2.1), (-1.6, 2.5, 3.0), (.4, 2.5, 2.0), (1.6, 3.1, .3)], closed=False)
        crate((-2.8, .7, 1.2), 1.9, .3)
        sack((-.6, -.8, 0), .9, (.3, .2, 0), 3)
    wheel((X + 6.4, y - 5.6, Z + .35), 1.9, (.15, .1, 0), broken=1)
    crate((X + 4.6, y - 2.0, Z + 1.0), 2.0, .7)
    crate((X - 7.4, y - 3.2, Z + .8), 1.7, 0, (.5, .3, .2))
    barrel((X + 7.4, y - 2.4, Z + .9), 2.6, 1.0, (math.pi / 2, 0, .9))
    sack((X - 5.4, y - 6.0, Z), .9, (.9, 0, 1), 8)
    # its rut scar and a snapped rail on the rim above
    limb('wegiel2', (X - 3, rim(X, 1) + 1.0, -.4), (X - 4.6, rim(X, 1) - 1.4, 2.4), .4, .2, 6)
    limb('wegiel2', (X + 3, rim(X, 1) + 1.0, -.4), (X + 4.0, rim(X, 1) - .6, 3.0), .4, .2, 6)


# ---------------------------------------------------------------- the toll hut, its signs, the bells
def glyph(kind, c, s, m='rzezba2', rz=0.0, tilt=0.0):
    """Invented toll signs on a board facing -Y (local): the wave-and-arc of the bridge, coins, a pack."""
    with place(c, rz=rz, ry=tilt):
        if kind == 'most':          # a sagging line between two humps
            for sx in (-1, 1):
                hull(m, [(sx * s * a, d, s * b) for a, b in ((.55, -.1), (1.0, -.1), (.92, .55), (.68, .5)) for d in (-.08, .1)])
            for i in range(4):
                x0, x1 = -.55 + i * .275, -.55 + (i + 1) * .275
                beam(m, (s * x0, 0, s * (.3 - .45 * (1 - (x0 / .55) ** 2))), (s * x1, 0, s * (.3 - .45 * (1 - (x1 / .55) ** 2))), .16 * s)
        elif kind == 'moneta':
            hull(m, [(s * .42 * math.cos(6.283 * j / 9), d, s * .42 * math.sin(6.283 * j / 9)) for j in range(9) for d in (-.12, .1)])
            hull('rzezba', [(s * .16 * math.cos(6.283 * j / 5), d, s * .16 * math.sin(6.283 * j / 5)) for j in range(5) for d in (-.18, .1)])
        elif kind == 'fala':
            for i in range(4):
                beam(m, (s * (-.8 + .4 * i), 0, s * (.12 if i % 2 else -.12)), (s * (-.4 + .4 * i), 0, s * (-.12 if i % 2 else .12)), .15 * s)


def toll_hut():
    global G
    G = 'chata_myta'
    rr = random.Random(77)
    with place((-28.5, -54.0, 0), rz=math.radians(78)):    # local -Y faces the road
        # stone footing, log walls, one corner sagging
        for k in range(14):
            a = 6.283 * k / 14
            x, y = max(-5.6, min(5.6, 8 * math.cos(a))), max(-4.6, min(4.6, 7 * math.sin(a)))
            rock('lupek2' if k % 2 else 'lupek', (x, y, .3), (1.6, 1.4, 1.2), 500 + k, 9)
        boxr('lupek2', -5.3, 5.3, -4.3, 4.3, -.6, 1.3)
        for i in range(8):
            z = 1.85 + i * 1.08
            for sy in (-1, 1):
                if sy < 0 and 2 <= i <= 5:       # the counter's opening
                    limb('drewno', (-5.6, -4.1, z), (-2.6, -4.1, z), .58, .56, 6)
                    limb('drewno', (2.8, -4.1, z), (5.7, -4.1, z), .56, .58, 6)
                else:
                    limb('drewno' if i % 2 else 'kora2', (-5.8 - rr.random() * .4, sy * 4.1, z), (5.8, sy * 4.1, z), .62, .57, 5)
            for sx in (-1, 1):
                limb('kora2' if i % 2 else 'drewno', (sx * 5.0, -4.8, z + .3), (sx * 5.0, 4.8, z + .3), .58, .6, 5)
        boxr('rzezba', -2.7, 2.9, -3.9, -3.5, 3.6, 8.2)
        boxr('ogien', -1.6, 1.8, -3.95, -3.8, 5.4, 7.2)
        LIGHTS.append((tuple(XF @ Vector((.1, -5.6, 6.4))), 260, (1.0, .66, .34)))
        boxr('deski', -3.1, 3.3, -6.0, -3.9, 3.45, 3.85)          # the counter
        for sx in (-2.6, 2.8):
            hull('belki', [(sx + d, y, z) for d in (-.2, .2) for y, z in ((-4.4, 1.6), (-4.4, 3.4), (-5.7, 3.4))])
        with place((.1, -4.2, 8.35), rx=-.95):                     # the raised shutter
            boxr('deski2', -2.9, 2.9, -3.0, 0, -.12, .12)
            for x in (-1.9, 0, 1.9):
                boxr('belki', x - .06, x + .06, -3.0, 0, .12, .18)
        coil('metal', (1.9, -5.1, 4.1), .55, 1, .22, .3, 7)
        crate((-1.7, -5.0, 4.45), 1.15, .2)
        hull('mosiadz', [(1.9 + .5 * math.cos(6.283 * j / 7), -5.1 + .5 * math.sin(6.283 * j / 7), z) for j in range(7) for z in (4.05, 4.4)])
        # steep crooked roof with slate courses, moss, a bent stovepipe
        z0, zr = 9.6, 17.2
        for sy in (-1, 1):
            n = 6
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                y0, y1 = sy * 6.8 * (1 - t0), sy * 6.8 * (1 - t1)
                a0, a1 = z0 - .8 + (zr - z0 + .8) * t0 ** 1.12, z0 - .8 + (zr - z0 + .8) * t1 ** 1.12
                sagz = .35 * math.sin(math.pi * (t0 + .1))
                w0, w1 = 7.2 - .5 * t0, 7.2 - .5 * t1
                hull('dach' if i % 2 else 'dach2', [(sx * w0, y0, a0 - sagz + d + (.5 if sx > 0 else 0)) for sx in (-1, 1) for d in (0, .55)] +
                     [(sx * w1, y1, a1 - sagz + d + (.5 if sx > 0 else 0)) for sx in (-1, 1) for d in (-.1, .25)])
            for k in range(3):
                t = rr.uniform(.1, .7)
                blob('mech', (rr.uniform(-5, 5), sy * 6.8 * (1 - t), z0 + (zr - z0 + .8) * t ** 1.12 - .3), (1.7, 1.2, .5), 520 + k + sy, 9)
        for sx in (-1, 1):
            hull('deski2', [(sx * 5.1 + d, y, z) for d in (-.2, .2) for y, z in ((-4.4, 9.9), (4.4, 9.9), (0, 16.4))])
        limb('belki', (-7.4, 0, zr - .15), (7.5, 0, zr + .5), .5, .45, 6)
        cyl('metal', (3.2, 2.2, 12), .55, 6.6, 7)
        cyl('metal', (3.2, 2.2, 18.8), .95, .7, 7, .2)
        # bench, barrel, firewood by the wall
        barrel((-6.9, -4.6, 0), 3.0, 1.15)
        for k in range(7):
            limb('kora', (6.9 + (k % 3) * .9 + (k // 3) * .3, -3.2, .5 + (k // 3) * .8), (6.9 + (k % 3) * .9 + (k // 3) * .3, .2, .5 + (k // 3) * .8), .44, .42, 6)
    # the great toll board by the road, leaning back on struts
    with place((-17.5, -63.0, 0), rz=math.radians(24), rx=-.10):
        for x in (-2.9, 2.9):
            limb('belki', (x, 0, -1), (x * 1.04, 0, 7.4), .5, .4, 6)
        for i in range(5):
            boxr('deski' if i % 2 else 'deski2', -3.7 - .2 * (i % 2), 3.7 + .15 * (i % 3), -.62, -.32, 2.3 + i * 1.16, 3.4 + i * 1.16)
        hull('dach', [(sx * 4.3, y, z) for sx in (-1, 1) for y, z in ((-1.4, 7.9), (.8, 7.9), (-.3, 9.2))])
        glyph('most', (0, -.74, 6.4), 2.5, 'p_krem')
        for x in (-2.3, 0, 2.3):
            glyph('moneta', (x, -.74, 4.6), 1.45, 'mosiadz')
        glyph('fala', (0, -.74, 3.0), 2.6, 'p_krem')
    with place((17.0, -66.0, 0), rz=math.radians(-20), rx=-.06):   # a smaller one: how deep it is
        limb('belki', (0, 0, -1), (.2, 0, 5.4), .45, .36, 6)
        hull('deski', [(x, y, z) for y in (-.65, -.3) for x, z in ((-2.2, 3.4), (1.9, 3.2), (2.9, 4.6), (2.0, 5.9), (-2.3, 6.0))])
        glyph('fala', (.1, -.74, 4.0), 1.7, 'p_krem')
        glyph('fala', (.1, -.74, 5.0), 1.7, 'p_krem')
    G = 'dzwony'
    big_bell(18.5, -58.5, 9.0, 1.7, 'belki')
    big_bell(-18.0, 57.0, 9.4, 1.7, 'wegiel2')
    for (x, y) in ((-14.8, -50.5), (14.6, -50.5), (14.4, -72.0), (-14.4, -75.0)):
        post_lantern(x, y, 0)
    for (x, y) in ((14.4, 50.0), (-14.6, 70.0)):
        post_lantern(x, y, 0, 5.0, 'wegiel2')


def big_bell(x, y, h, r, m):
    """A bronze warning bell under a tripod of leaning trunks, its clapper rope tied to one leg."""
    apex = Vector((x, y, h))
    for k in range(3):
        a = 6.283 * k / 3 + .5
        limb(m, (x + 3.5 * math.cos(a), y + 3.5 * math.sin(a), -.6), apex + Vector((-.5 * math.cos(a), -.5 * math.sin(a), 1.4)), .52, .34, 7)
    coil('lina', (x, y, h - .5), .75, 3, .25, .46, 7)
    zb = h - 1.6
    prof = [(0, .35), (-.5, .75), (-1.6, .95), (-2.6, 1.25), (-3.1, 1.65)]
    for (za, ra), (zc, rc) in zip(prof[:-1], prof[1:]):
        hull('mosiadz', [(x + q * r / 1.65 * math.cos(6.283 * j / 9), y + q * r / 1.65 * math.sin(6.283 * j / 9), zb + z)
                         for z, q in ((za, ra), (zc, rc)) for j in range(9)])
    cyl('metal', (x, y, zb - 3.7), .38, .8, 6)
    rope('lina2', [(x, y, zb), (x, y, h - .2)], .22, 4)
    a = .5
    rope('lina2', sagged((x, y, zb - 3.5), (x + 2.9 * math.cos(a), y + 2.9 * math.sin(a), 1.8), .7, 4), .12, 4)


# ---------------------------------------------------------------- the Duskwood end: spruces, roots, moss, ferns
def spruce(x, y, h, seed, z0=0.0):
    rr = random.Random(seed)
    lx, ly = rr.uniform(-.04, .04) * h, rr.uniform(-.04, .04) * h
    limb('kora', (x, y, z0 - 1), (x + lx, y + ly, z0 + h * .9), h * .026 + .25, .15, 6)
    n = 6
    for i in range(n):
        t = i / (n - 1)
        z = z0 + h * (.16 + .70 * t)
        r = h * .19 * (1 - t) ** .85 + .7
        th = h * .23 * (1 - .35 * t)
        cx, cy = x + lx * (z - z0) / h, y + ly * (z - z0) / h
        a0 = rr.uniform(0, 6.28)
        m = 'igly2' if i < 2 else ('igly' if i % 2 else 'igly3')
        # a drooping skirt: star-shaped rim, lifted between the boughs
        k = 7
        apex = Vector((cx, cy, z + th))
        ring = []
        for j in range(2 * k):
            q = a0 + math.pi * j / k
            f = 1.0 if j % 2 == 0 else .66
            jr = rr.uniform(.9, 1.1)
            ring.append(Vector((cx + r * f * jr * math.cos(q), cy + r * f * jr * math.sin(q), z - (.10 * r if j % 2 == 0 else -.16 * r))))
        for j in range(2 * k):
            poly(m, [apex, ring[j], ring[(j + 1) % (2 * k)]])
        poly('igly2', list(reversed(ring)))


def fern(x, y, s, seed):
    rr = random.Random(seed)
    for k in range(6):
        a = 6.283 * k / 6 + rr.uniform(-.2, .2)
        c, d = math.cos(a), math.sin(a)
        L = s * rr.uniform(1.4, 2.1)
        hull('mech2' if k % 2 else 'igly3', [(x, y, 0), (x + c * L * .55 - d * .35 * s, y + d * L * .55 + c * .35 * s, .9 * s),
                                              (x + c * L * .55 + d * .35 * s, y + d * L * .55 - c * .35 * s, .9 * s), (x + c * L, y + d * L, .35 * s)])


def duskwood():
    global G
    G = 'bor'
    rr = random.Random(5)
    for k, (x, y, h) in enumerate(((-40, -38.5, 37), (-37.5, -66, 44), (-22, -73, 34), (39, -37.5, 34), (31, -45, 43), (39.5, -53, 38), (27.5, -61, 33),
                                   (30.5, -71, 41), (19.5, -76, 30), (-40.5, -49.5, 28))):
        spruce(x, y, h, 600 + k)
        for j in range(3):
            a = rr.uniform(0, 6.28)
            limb('kora2', (x + .5 * math.cos(a), y + .5 * math.sin(a), .8), (x + 3.4 * math.cos(a), y + 3.4 * math.sin(a), -.4), .5, .15, 5)
    # moss cushions, ferns, a fallen trunk, slate outcrops
    for k, (x, y, a, b) in enumerate(((-33, -41, 5, 3.4), (28, -39, 4.4, 3), (34, -61, 5, 3.6), (-20, -66, 4, 3), (22, -52, 3.6, 2.6), (-38, -57, 4, 3), (18, -73, 3.4, 2.4))):
        blob('mech' if k % 2 else 'mech2', (x, y, .1), (a, b, .9), 640 + k, 13)
    for k in range(13):
        s = rr.choice((-1, 1))
        fern(s * rr.uniform(16, 40), rr.uniform(-76, -37), rr.uniform(.9, 1.5), 660 + k)
    limb('kora2', (21, -34.5, 1.0), (36, -31.5, 1.3), 1.35, 1.0, 9)
    limb('rzezba2', (36, -31.5, 1.3), (36.3, -31.45, 1.3), .8, .75, 9)
    for k in range(3):
        blob('mech', (24 + k * 4, -33.9 + k * .8, 2.0), (1.8, 1.1, .5), 690 + k, 9)
    for k in range(5):
        cyl('kora2', (22.5 + k * .8, -47 - (k % 2) * .9, 0), .16, .8, 5)
        cyl('grzyb', (22.5 + k * .8, -47 - (k % 2) * .9, .7), .62, .4, 7, .15)


# ---------------------------------------------------------------- the Ashen end: scorched rock, embers, thorns
def charred_tree(x, y, h, seed):
    rr = random.Random(seed)
    b = Vector((x, y, -.8))
    p1 = Vector((x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), h * .45))
    p2 = p1 + Vector((rr.uniform(-2, 2), rr.uniform(-2, 2), h * .4))
    limb('wegiel', b, p1, .06 * h, .042 * h, 7)
    limb('wegiel2', p1, p2, .042 * h, .06, 6)
    for k in range(6):
        t = rr.uniform(.35, .9)
        q = b.lerp(p1, t) if k < 3 else p1.lerp(p2, t * .8)
        a = 6.283 * k / 6 + rr.uniform(-.4, .4)
        L = h * rr.uniform(.2, .34)
        m = q + Vector((math.cos(a) * L * .7, math.sin(a) * L * .7, L * .35))
        limb('wegiel', q, m, .02 * h, .012 * h, 5)
        limb('wegiel2', m, m + Vector((math.cos(a + .6) * L * .4, math.sin(a + .6) * L * .4, L * .55)), .012 * h, .03, 4)
    beam('zar', (x + .06 * h, y, .3), (x + .052 * h, y + .1, h * .16), .22)


def ashen():
    global G
    G = 'pustkowia'
    rr = random.Random(8)
    # organ-pipe basalt clusters at the terrace's back and sides
    for k, (x, y, n, h) in enumerate(((-39, 41, 7, 17), (40, 45, 8, 20), (-36, 62, 8, 23), (34, 62, 7, 18), (24.5, 76, 6, 15))):
        for j in range(n):
            a = 2.4 * j
            d = 1.5 * math.sqrt(j) * 1.35
            r = rr.uniform(1.25, 1.8)
            hh = h * (1 - .09 * j) * rr.uniform(.8, 1.05)
            tx = rr.uniform(-.8, .8)
            pts = [(x + d * math.cos(a) + r * math.cos(6.283 * q / 6), y + d * math.sin(a) + r * math.sin(6.283 * q / 6), z)
                   for q in range(6) for z in (-1, hh + tx * math.cos(6.283 * q / 6))]
            hull(('bazalt', 'bazalt2', 'bazalt3')[j % 3], pts)
    for k, (x, y, s) in enumerate(((-29, 47, 3), (30, 37.5, 3.2), (21.5, 56, 2.6), (-24, 58, 2.4), (-31, 38, 2.6), (18, 72, 2.2), (-18, 74, 2.6), (28, 50, 2))):
        rock('bazalt' if k % 2 else 'bazalt3', (x, y, .4), (s, s * .8, s * .8), 700 + k, 12)
        blob('popiol', (x + s * .7, y + .6 * s, .05), (s * 1.3, s, .5), 720 + k, 10)
    # ground cracks: a charred lip with embers in it
    for k, (x, y, rz, n) in enumerate(((-24, 43, .4, 4), (25, 44, 2.2, 4), (20.5, 67, 1.1, 4), (-26, 68, 2.6, 5), (33, 54, .2, 4))):
        p = Vector((x, y, .1))
        for j in range(n):
            q = p + Vector((math.cos(rz) * 1.9, math.sin(rz) * 1.9, 0))
            beam('wegiel', p - Vector((0, 0, .02)), q - Vector((0, 0, .02)), .26, 1.05)
            beam('zar', p + Vector((0, 0, .06)), q + Vector((0, 0, .06)), .26, .42 - .04 * j)
            p = q
            rz += rr.uniform(-.75, .75)
        LIGHTS.append(((x, y, 1.6), 60, (1.0, .4, .14)))
    for k, (x, y, h) in enumerate(((-28, 53.5, 22), (26, 69, 25), (37, 37.5, 19), (-20, 66, 15))):
        charred_tree(x, y, h, 740 + k)
    for k, (x, y, s) in enumerate(((-24, 37.5, 1.5), (23, 36.5, 1.3), (-33, 55, 1.7), (20, 61, 1.2), (31, 57, 1.6), (-18.5, 64, 1.1), (-19, 50, 1.2), (24, 60, 1.4),
                                   (36, 51, 1.4))):
        thorn_bush((x, y, -.1), s * 1.25, 760 + k)


# ---------------------------------------------------------------- the rims and walls: rocks, ledges, rope fences
def rims():
    global G
    G = 'skaly'
    rr = random.Random(12)
    for s, mats in ((-1, ('lupek', 'lupek2', 'lupek3')), (1, ('bazalt', 'bazalt2', 'bazalt3'))):
        # boulders along the lip and buttresses down the face under it
        for x in (-44, -38, -19.5, 21, 26, 33, 39.5, 45):
            x += rr.uniform(-1, 1)
            y = rim(x, s)
            rock(mats[rr.randrange(3)], (x, y + s * .6, .1), (rr.uniform(2.2, 3.6), rr.uniform(1.6, 2.4), rr.uniform(1.4, 2.6)), 800 + int(x * 3) + s, 10)
        for k, x in enumerate((-46, -37, -17, -5, 6, 17, 34, 43)):
            if s > 0 and x in (-17, -5):
                continue                        # the cart's ledge
            z1 = rr.uniform(-9, -4)
            for q in range(3):
                xx = x + (q - 1) * 3.1 + rr.uniform(-.5, .5)
                zt = z1 - (0, 0, 0)[q] + (rr.uniform(-7, -2) if q != 1 else 0)
                h = rr.uniform(14, 26)
                r = rr.uniform(1.7, 2.6)
                yt, yb = face(xx, s, zt) + s * .2, face(xx, s, zt - h) + s * .6
                a0 = rr.uniform(0, 1)
                top = [(xx + r * .8 * math.cos(a0 + 1.047 * k2), yt + r * .8 * math.sin(a0 + 1.047 * k2), zt + rr.uniform(-1.3, .8)) for k2 in range(6)]
                bot = [(xx + r * 1.15 * math.cos(a0 + 1.047 * k2), yb + r * math.sin(a0 + 1.047 * k2), zt - h) for k2 in range(6)]
                hull(mats[(k + q) % 3], top + bot)
            blob('mech' if s < 0 else 'popiol', (x, face(x, s, z1), z1 + .3), (1.9, 1.7, .6), 830 + k, 9)
        # posts and a rope along the open rim either side of the towers
        for sx in (-1, 1):
            prev = None
            for x in ((22, 28.5, 35, 41.5) if sx > 0 else (-33, -38, -43)):
                y = rim(x, s) + s * 2.4
                limb('belki' if s < 0 else 'wegiel2', (x, y, -.8), (x + rr.uniform(-.3, .3), y - s * .2, 3.5), .36, .28, 6)
                q = Vector((x, y - s * .2, 3.2))
                if prev:
                    rope('lina2', sagged(prev, q, .5, 3), .2, 4)
                prev = q
    # boulders the back stays are tied to
    for sx in (-1, 1):
        rock('lupek2', (sx * 23.5, -63.0, .4), (2.6, 2.4, 2.4), 860 + sx, 12)
        rock('bazalt', (sx * 23.5, 63.0, .4), (2.6, 2.4, 2.4), 864 + sx, 12)
    # scree and drowned planks round the stream
    for k in range(14):
        x = rr.uniform(-55, 50)
        s = rr.choice((-1, 1))
        if 8 < x < 36:
            continue
        rock('lupek2' if s < 0 else 'bazalt3', (x, .14 * x + s * rr.uniform(8, 12), -46.5), (rr.uniform(1.5, 3.4), rr.uniform(1.5, 3), rr.uniform(1.2, 2.6)), 880 + k, 9)


# ---------------------------------------------------------------- render-only context: the way's real ground
def context_scene(g, top):
    global G
    G = g
    rr = random.Random(3)
    rows = [[min(float(v) - 45.4, top) for v in ln.split()] for ln in open(TEREN)]
    STEP = 2.5
    X0, Y0 = -200.0, -160.0
    mats = {k: BM.setdefault(G, {}).setdefault(k, bmesh.new()) for k in ('c_ground', 'c_moss', 'c_slate', 'c_slate2', 'c_basalt', 'c_basalt2', 'c_ash', 'c_mud')}
    rr = random.Random(4)
    for j in range(len(rows) - 1):
        for i in range(len(rows[0]) - 1):
            x, y = X0 + i * STEP, Y0 + j * STEP
            z = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            sl = max(z) - min(z)
            nz = math.sin(x * .11 + 1.3 * math.sin(y * .07)) + math.sin(y * .13 + 2.1 * math.sin(x * .05 + 1)) + rr.uniform(-.35, .35)
            dusk = y + nz * 5 < 0
            if max(z) < -46.5:
                m = 'c_mud'
            elif sl > 2.6:
                m = ('c_slate' if nz > 0 else 'c_slate2') if dusk else ('c_basalt' if nz > 0 else 'c_basalt2')
            elif abs(x) < 9:
                m = 'c_ground' if dusk else 'c_ash'
            else:
                m = ('c_moss' if nz > -.7 else 'c_ground') if dusk else ('c_ash' if nz > -.4 else 'c_basalt')
            b = mats[m]
            v = [b.verts.new((x + dx * STEP, y + dy * STEP, zz)) for (dx, dy), zz in zip(((0, 0), (1, 0), (1, 1), (0, 1)), z)]
            b.faces.new((v[0], v[1], v[2]))
            b.faces.new((v[0], v[2], v[3]))
    lo = top - .5 if top < 100 else -5.0
    for a, b, c, d in ((-3000, 3000, -3000, -159), (-3000, 3000, 159, 3000), (-3000, -199, -159, 159), (199, 3000, -159, 159)):
        boxr('c_slate2' if b < 160 and d < 0 else 'c_basalt2', a, b, c, d, lo - 60, lo)
    boxr('c_water', -200, 200, -45, 45, -49, -47.9)
    rr = random.Random(9)
    for k in range(60):          # forest on Duskwood's heights
        x = rr.uniform(-190, 190)
        y = rr.uniform(-155, -45)
        i, j = int((x - X0) / STEP), int((y - Y0) / STEP)
        zz = rows[j][i]
        if zz < (20 if top > 100 else 1e9):
            continue
        h = rr.uniform(20, 36)
        for q in range(4):
            cyl('c_moss' if q % 2 else 'c_slate2', (x, y, zz + h * (.12 + .2 * q)), h * .2 * (1 - .2 * q), h * .3, 7, 0.0, (0, 0, q))
    for k in range(16):
        x = -1700 + k * 230 + rr.uniform(-60, 60)
        cyl('c_far' if k % 2 else 'c_far2', (x, 1300 + rr.uniform(-150, 150), -60), rr.uniform(200, 280), rr.uniform(160, 330), 6, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_far' if k % 2 else 'c_far2', (1300 + rr.uniform(-150, 150), x, -60), rr.uniform(200, 280), rr.uniform(140, 280), 6, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_far' if k % 2 else 'c_far2', (-1300 + rr.uniform(-150, 150), x, -60), rr.uniform(200, 280), rr.uniform(140, 280), 6, 0.0, (0, 0, rr.uniform(0, 3)))
    if g == 'ctx_cut':           # the sky's bounce down in the chasm
        LIGHTS.append(((-30, -4, -20), 9000, (.5, .62, 1.0)))
        LIGHTS.append(((52, 6, -20), 9000, (.6, .6, .9)))
    for (fx, fy, fz, frz) in FIGS:
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


TEREN = arg('--teren', os.path.join(HERE, 'teren.txt'))
FIGS = [(-2.0, -14.0, deck_z(-14), 0.2), (19.0, 1.0, PLAT, 1.2), (2.5, -48.0, .05, 0.0)]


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
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if not g.startswith('ctx') else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('most_' if not g.startswith('ctx') else '') + g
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
    bg.inputs['Strength'].default_value = 1.7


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
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.8'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 4.2
    sun.data.color = (1.0, 0.62, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(44), 0, math.radians(-42)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.6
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
        ((-86.0, -13.0, 12.0), (4.0, 1.0, 7.0), 18.5, 'PERSP'),       # (1) along the chasm from the west: the whole span
        ((-96.0, -40.0, 74.0), (0.0, 2.0, 2.0), 22, 'PERSP'),      # (2) 3/4 game camera from Duskwood
        ((90.0, -17.0, 44.0), (3.0, 1.0, 4.0), 21, 'PERSP'),       # (3) 3/4 from Ashen
        ((2.0, -80.0, 5.6), (0.0, 0.0, 10.0), 19, 'PERSP'),          # (4) player eye on the road out of Duskwood
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),        # (5) top-down
        ((-6.0, -22.0, 2.6), (24.0, 8.0, -2.0), 20, 'PERSP'),       # (6) from the deck to the pinnacle
        ((-58.0, -8.0, -14.0), (-14.0, 12.0, -12.0), 24, 'PERSP'),  # (7) the old bridge and the cart
        ((1.0, 3.0, 3.0), (30.0, 1.0, -1.5), 17, 'PERSP'),          # (8) onto the plateau
        ((4.0, -48.0, 8.0), (-22.0, -60.0, 5.0), 18, 'PERSP'),      # (9) the toll hut and its board
        ((-6.0, 84.0, 8.0), (3.0, 40.0, 8.0), 17, 'PERSP'),         # (10) the Ashen terrace, looking back
    ]
    FULL = (4, 6, 8, 9, 10)
    only = [int(c, 36) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        full = i in FULL
        bpy.data.objects['ctx_full'].hide_render = not full
        bpy.data.objects['ctx_cut'].hide_render = full
        sc.view_settings.exposure = float(arg('--exposure', '0.8')) + (0.9 if full else 0)
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 215.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    towers()
    spires()
    deck()
    ropes()
    pinnacle()
    old_bridge()
    cart_ledge()
    toll_hut()
    duskwood()
    ashen()
    rims()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wiszacy_most')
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
    # the open ground: nothing over 0.6 studs inside the plazas, the plateau's fighting ring and over the deck
    for nm, px, py, pr, pz in (('PLAZA bor', 0, -61, 13, 0), ('PLAZA pustkowia', 0, 58, 13, 0), ('PLATEAU', 18.0, 3.2, 8.5, PLAT)):
        bad = [(o.name, [round(c, 1) for c in o.matrix_world @ v.co]) for o in objs for v in o.data.vertices if math.hypot((o.matrix_world @ v.co).x - px, (o.matrix_world @ v.co).y - py) < pr and pz + .6 < (o.matrix_world @ v.co).z < pz + 8]
        print(nm, 'free' if not bad else bad[:12])
    bad = [(o.name, [round(c, 1) for c in o.matrix_world @ v.co]) for o in objs for v in o.data.vertices if abs((o.matrix_world @ v.co).x) < 7 and -80 < (o.matrix_world @ v.co).y < 80 and deck_z((o.matrix_world @ v.co).y) + .5 < (o.matrix_world @ v.co).z < deck_z((o.matrix_world @ v.co).y) + 7]
    print('WAY +-7', 'free' if not bad else bad[:12])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        # the real canyon (walls 50 studs over the road) and one cut down to 10 studs, so the outside views see in
        for g, top in (('ctx_full', 1e9), ('ctx_cut', 10.0)):
            context_scene(g, top)
            build_group(g, BM[g], ctxc)
        render_all()


main()
