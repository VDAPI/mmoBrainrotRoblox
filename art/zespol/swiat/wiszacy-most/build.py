"""Wiszacy Most v03 (swiat.wiszacy-most): the Hanging Bridge, the mountain shortcut Mroczny Bor -> Spalone Pustkowia (lvl 45).

A great suspension bridge of whole trunks, planks and thick ropes over the real chasm of the way `wiszacy_most`
(Data/Terrain/Passes: rims 29 studs either side of the stream, 48 deep). At the Duskwood end (-Y) the cables hang from
two leaning trunk towers carved as old forest watchers, among dark spruces, roots, moss and lanterns; at the Ashen
end (+Y) from two leaning basalt spires among scorched rock, embers, charred trees and thorn bushes. The deck's planks
turn from mossy through grey to charred along the crossing. Halfway a rock pinnacle rises out of the stream beside the
deck, with a small fighting plateau, a lookout and two needles. Below: the older bridge torn in two, a wrecked cart on
a ledge. (v03, after a critic's 87: iron only where it carries the bridge, smooth bars for the rails and rods for the back
stays; the fires of many tongues; no cap of a buried merlon peeping out of a needle.) On the Duskwood terrace the toll hut with its invented signs; warning bells, pennants, frayed ropes.

Units: 1 Blender unit = 1 stud. Origin = where the way crosses the stream, at the deck ends' height (world y 45.4).
+Y runs along the way towards Ashen, +X is right of the travel (world: south-east). Blender Z up, the GLB is Y up.
One object per element group (most_<group>), each with its own material slots, object origin = bottom centre; the
1-stud marker cube `world_hanging_bridge_01__ref` sits at the scene origin. The renders' ground is the way's real height
map with the wider terraces proposed in WPISY.md (teren.txt); it is not in the GLB.

    /tmp/bpyenv/bin/python build.py --ver v03 [--no-render] [--samples 24] [--shots 1234] [--res 50]
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import rzezba as R3  # noqa: E402
VER = arg('--ver', 'v03')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_hanging_bridge_01'

PAL = {
    # Duskwood: slate, moss, trunks, needles
    'lupek': '#5C6168', 'lupek2': '#4A5057', 'lupek3': '#72777D', 'mech': '#4E6B3A', 'mech2': '#3C5732',
    'kora': '#43362B', 'kora2': '#58483A', 'rzezba2': '#7A6650',
    'igly': '#24442F', 'igly2': '#203C2A', 'igly3': '#2F5239', 'kosc': '#B7A98A',
    # Ashen: basalt, ash, char, embers
    'bazalt': '#3E3D44', 'bazalt2': '#55535C', 'bazalt3': '#2C2B31', 'popiol': '#8E877F', 
    'wegiel': '#221D1B', 'wegiel2': '#3A312C', 'ciern': '#5E4B3C', 'zar': '#FF5A14',
    # the bridge: planks from mossy to charred, trunks, ropes
    'deski_m': '#5F6146', 'deski': '#75604A', 'deski2': '#64513F', 'deski_p': '#857A6D', 'deski_w': '#4A3D34',
    'belki': '#3B2A1F', 'drewno': '#5A4636', 'lina': '#A8946C', 'lina2': '#7E6C4E',
    # toll hut, cart, bells, pennants
    'dach': '#343B47', 'metal': '#2C2C31', 'mosiadz': '#B08A48', 'ogien': '#FFB35C',
    'plomien': '#FF8A2C', 
    'p_ziel': '#2C4A40', 'p_krem': '#9C907A', 'p_rdza': '#7E3A26',
    
}
EMIT = {'zar': 1.0, 'ogien': 2.2, 'plomien': 1.8}
ROUGH = {'metal': 0.5, 'mosiadz': 0.35}
METAL = {'metal': 0.5, 'mosiadz': 0.7}
CTX = {'c_ground': '#5F5242', 'c_moss': '#465A36', 'c_slate': '#4E545B', 'c_slate2': '#3F444B', 'c_basalt': '#35343A',
       'c_basalt2': '#2B2A2F', 'c_ash': '#5C5651', 'c_mud': '#3E362C', 'c_water': '#17585F', 'c_man': '#B3281F',
       'c_far': '#3A3F58', 'c_far2': '#4A4258', 'c_volc': '#2E2729', 'c_lava': '#FF6A1F'}
EMIT.update({'c_lava': 3.0})
ROUGH['c_water'] = 0.6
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


ALIAS = {'grzyb': 'kosc', 'p_nieb': 'p_ziel', 'plomien2': 'ogien', 'obrecz': 'metal', 'plotno': 'p_krem', 'worek': 'lina', 'beczka': 'drewno', 'popiol2': 'popiol',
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


def tongue(m, c, h, r, lean, seed, n=6):
    """One lick of fire: rings drawn in, turned and bent towards the tip."""
    rr = random.Random(seed)
    a0 = rr.uniform(0, 6)
    rings = []
    for t, k in ((0.0, .55), (.18, 1.0), (.42, .74), (.7, .34), (1.0, .02)):
        w = math.sin(t * 5 + a0) * .2 * r
        rings.append([Vector((c[0] + lean[0] * t * t + w + k * r * math.cos(a0 + t * 1.4 + math.tau * i / n),
                              c[1] + lean[1] * t * t + k * r * math.sin(a0 + t * 1.4 + math.tau * i / n), c[2] + h * t)) for i in range(n)])
    loft((m,), rings)


def flame(c, s=1.0):
    """A watch fire: charred logs, a tall leaning tongue with a bright heart, lower ones licking up round it."""
    x, y, z = c
    for k in range(4):
        a = math.tau * k / 4 + .5
        beam('wegiel', (x + .15 * s * math.cos(a), y + .15 * s * math.sin(a), z + .75 * s), (x + .85 * s * math.cos(a), y + .85 * s * math.sin(a), z + .05 * s), .28 * s)
    sd = int(abs(x) * 10)
    tongue('plomien', (x, y, z + .1 * s), 2.9 * s, .52 * s, (.42 * s, .2 * s), sd, 6)
    for k in range(5):
        a = math.tau * k / 5 + .3
        tongue('plomien', (x + .42 * s * math.cos(a), y + .42 * s * math.sin(a), z + .1 * s), (1.35 + .28 * (k * 2 % 5) / 2) * s, .27 * s,
               ((.28 * math.cos(a) + .16) * s, (.28 * math.sin(a) + .08) * s), sd + 3 + k, 5)
    for k in range(3):       # the bright heart, seen between the tongues
        a = math.tau * k / 3 + 1.0
        tongue('plomien2', (x + .5 * s * math.cos(a), y + .5 * s * math.sin(a), z + .1 * s), 1.0 * s, .2 * s, (.1 * s, .05 * s), sd + 20 + k, 4)


def lantern(c, size=1.0, light=True, hang=0.0):
    x, y, z = c
    s = size
    if hang:
        beam('metal', (x, y, z + 0.7 * s), (x, y, z + 0.7 * s + hang), 0.08)
    cyl('metal', (x, y, z + 0.5 * s), 0.55 * s, 0.4 * s, 4, 0.1 * s, (0, 0, math.pi / 4))
    box('ogien', (x, y, z), (0.62 * s, 0.62 * s, 0.9 * s))
    for dx in (-1, 1):
        for dy in (-1, 1):
            cyl('metal', (x + dx * 0.34 * s, y + dy * 0.34 * s, z - .5 * s), .1 * s, 1.0 * s, 3)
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
    n = 8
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
        limb('ciern', p1, p2, 0.09, 0, 3)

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


# the game's ground under the model (tools/world_audit.luau's dump, a stud apart), further out the way's own (teren.txt)
with open(os.path.join(HERE, 'teren_gra.txt')) as fh:
    GX, GY = (int(v) for v in fh.readline().split())
    GRID = [[float(v) for v in ln.split()] for ln in fh]


def ground(x, y):
    fx = min(max(x - GX, 0), len(GRID[0]) - 1.001)
    fy = min(max(y - GY, 0), len(GRID) - 1.001)
    i, k = int(fx), int(fy)
    u, v = fx - i, fy - k
    return (GRID[k][i] * (1 - u) + GRID[k][i + 1] * u) * (1 - v) + (GRID[k + 1][i] * (1 - u) + GRID[k + 1][i + 1] * u) * v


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
        limb(m, p, q, 0.09 * s, 0, 3)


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
                limb('kora' if k % 2 else 'drewno', (2.1 * math.cos(a), 2.1 * math.sin(a), H - 6), (2.5 * math.cos(a), 2.5 * math.sin(a), H - 5 + L), 1.15, 0, 5)
            # two lesser trunks lashed to its sides
            for k, (a, L, r) in enumerate(((.5, 37, 1.9), (2.75, 31, 1.7), (1.65, 41, 1.6))):
                x, y = 5.2 * math.cos(a), 5.0 * math.sin(a)
                x2, y2 = 4.3 * math.cos(a + .1), 4.1 * math.sin(a + .1)
                limb('kora2' if k % 2 else 'drewno', (x * 1.2, y * 1.2, -.5), (x2, y2, L), r, r * .75, 7)
            for z, r, t in ((4.6, 5.6, 2), (28.5, 5.0, 2), (hs - 1.0, 3.3, 4)):
                coil('lina' if t != 2 else 'lina2', (0, .4 if z < 30 else 0, z), r + (0.6 if z < 30 else 0), t, .42, .74, 9)
            # the forest's warden, hooded, carved out of the trunk: he looks down the road at whoever comes
            sculpt(warden(s), Matrix.Translation((0, -2.6, 8.6)) @ Matrix.Scale(1.18, 4), ('rzezba', 'drewno', 'rzezba2'))
            # carved bands: invented leaf-and-wave notches, over his hood and on the trunk's back, over the deck
            for z, r in ((33.6, 3.72),):
                for k in range(12):
                    a = 6.283 * k / 12
                    with place((r * math.cos(a), r * math.sin(a), z), rz=a + math.pi / 2):
                        hull('rzezba2' if k % 2 else 'rzezba', [(-.6, -.25, -1.3), (.6, -.25, -1.3), (0, -.25, 1.4), (-.6, .4, -1.3), (.6, .4, -1.3), (0, .4, 1.4)])
            # shelves of bracket fungus and moss on the weather side
            for k in range(4):
                a = rr.uniform(.2, 2.9)
                z = rr.uniform(8, 30)
                r = 5.0 - z * .045
                blob('grzyb' if k % 3 == 0 else 'mech', (r * math.cos(a), r * math.sin(a), z), (1.5, 1.3, .4), 60 + k, 8)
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
                p2 = Vector((p2.x, rim(p2.x, -1) + .2, 0))
                p2.z = ground(p2.x, p2.y) + .1
                x3 = p2.x + rr.uniform(-1, 1)
                p3 = Vector((x3, wall_y(x3, -1, -9), -9))
                x4 = x3 + rr.uniform(-1.5, 1.5)
                p4 = Vector((x4, wall_y(x4, -1, -17) - .5, -17))
                limb('kora2', p1, p2, .95, .8, 6)
                limb('kora', p2, p3, .8, .5, 5)
                limb('kora', p3, p4, .5, .15, 4)
            else:
                p2.z = ground(p2.x, p2.y) - .5
                limb('kora2', p1, p2, .95, .3, 6)
        blob('mech', (c[0] + s * 4.0, c[1] - 3.5, .3), (4.2, 3.4, .8), 71 + s, 12)


HEADS = {}


def warden(kind):
    """A hooded warden's head and long beard, 0..15 high, looking to -Y: stern, worn, no smile. kind -1, 1 the forest's two
    (the second younger, his hood pulled lower), 2 the burnt land's (a cracked helm), 3 the same with half of it gone."""
    if kind in HEADS:
        return HEADS[kind]
    ash = kind >= 2
    back = kind >= 12          # (seen from the bridge only, further off)
    key, kind = kind, kind % 10
    low = .5 if kind == 1 else 0.0

    def f(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        Q = P.copy()
        Q[..., 0] = np.abs(x)
        face_ = R3.ball(P, (0, -.2, 8.2), (2.6, 3.1, 4.6))
        # cheekbones, the long hollow under them, the jaw
        face_ = R3.smin(face_, R3.ball(Q, (1.75, -2.1, 7.6), (.85, .9, .7)), .6)
        face_ = R3.cut(face_, R3.ball(Q, (2.1, -3.2, 5.9), (.8, 1.0, 1.3)), .5)
        # the brow: two heavy ridges falling to the nose
        face_ = R3.smin(face_, R3.cone(Q, (2.5, -2.3, 10.4 - low), (.25, -3.4, 9.35 - low), .62, .72), .25)
        face_ = R3.cut(face_, R3.ball(Q, (1.2, -3.35, 8.65 - low * .6), (.85, 1.15, .5)), .12)
        face_ = R3.smin(face_, R3.cone(P, (0, -3.2, 9.4), (0, -4.15, 6.7), .38, .72), .2)
        face_ = R3.cut(face_, R3.rot(P, (0, -3.6, 5.6))[..., 2] ** 2 * 6 + (np.abs(x) - 1.2) * .8 + np.maximum(y + 2.2, -9), .15)
        # the hood round it, deep, falling on to the breast; or a plain helm of the burnt land
        r = (3.9, 3.9, 6.6) if not ash else (3.8, 3.8, 5.9)
        hood = R3.ball(P, (0, .7, 9.0), r)
        hood = R3.cut(hood, R3.ball(P, (0, -3.6, 7.7), (2.75, 3.2, 4.6)), .3)
        hood = R3.smin(hood, R3.cone(Q, (3.0, .3, 6.5), (2.7, .8, 0.6), 1.35, 1.7), .8)
        if ash:
            hood = R3.smin(hood, R3.cone(P, (0, -3.0, 11.4), (0, 1.0, 15.2), .55, .5), .3)
            hood = R3.smin(hood, R3.cone(Q, (3.2, -1.8, 10.2), (3.4, -1.4, 5.4), .75, .5), .3)
        out = R3.smin(face_, hood, .18)
        # the beard in plaits, widest at the jaw, its end broken straight
        beard = R3.cone(P, (0, -2.3, 5.0), (0, -1.6, .2), 1.95, 1.0)
        beard = beard + .20 * np.cos(x * 4.4) * np.clip((5.4 - z) / 2, 0, 1)
        out = R3.smin(out, beard, .25)
        out = np.maximum(out, -z + .2)
        out = out + .10 * R3.noise(P, .9, kind + 3)
        if kind == 3:      # half of the helm and an eye broken off along a slant
            out = R3.smax(out, (x * .75 + (z - 9.6) * .65 - (y + 2) * .15 + .35 * R3.noise(P, 1.1, 5)), .15)
        return out
    HEADS[key] = R3.Shape(f, (-5.2, -5.6, 0), (5.2, 4.6, 16.2), .34, HEAD_TRIS['forest' if not ash else 'back' if back else 'burnt'])
    return HEADS[key]


HEAD_TRIS = {'forest': 580, 'burnt': 400, 'back': 300}


def sculpt(s, M, mats):
    """the shape's faces by their openness: hollow, plain, ridge"""
    _, n, o = s.tone(.55)
    det = M.determinant() < 0
    for t, q in zip(s.f, o):
        pts = [M @ Vector(s.v[i]) for i in t]
        if det:
            pts.reverse()
        poly(mats[0] if q < .62 else (mats[2] if q > 1.04 else mats[1]), pts)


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
                h = H * rr.uniform(.16, .5)
                if abs(math.sin(a)) > .6:          # low under the wardens' beards
                    h = rr.uniform(6.0, 9.5)
                cols.append((6.1 * math.cos(a) * .92, 6.1 * math.sin(a) * .92, rr.uniform(1.5, 2.1), h))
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
                if k in (7, 9, 11):      # ash settled on the low tops
                    hull('popiol', [(x + r * .7 * math.cos(q), y + r * .7 * math.sin(q), h + (math.cos(q) * tx + math.sin(q) * ty) * r * 1.3 + d)
                                    for q in (0, 1.05, 2.1, 3.14, 4.2, 5.24) for d in (-.2, .3)])
            # the burnt land's wardens: helmed, cut out of the basalt, one towards the road up from the Wastes, one towards
            # the bridge; the southern spire's outer one has lost half its helm
            for d in (-1, 1):
                M = Matrix.Translation((0, d * 4.1, 9.0)) @ Matrix.Rotation(0 if d < 0 else math.pi, 4, 'Z') @ Matrix.Scale(1.14, 4)
                sculpt(warden((3 if s * d > 0 else 2) + (10 if d < 0 else 0)), M, ('bazalt3', 'bazalt2', 'bazalt2'))
            # iron bands where the chains are made fast
            for z, r, t in ((hs - 1.2, 5.6, 3),):
                coil('metal', (0, 0, z), r, t, .45, 1.15, 10)
            # embers glowing in the clefts at the foot
            for k in range(7):
                a = 6.283 * k / 7 + .5
                beam('zar', (6.7 * math.cos(a), 6.7 * math.sin(a), -.4), (6.0 * math.cos(a + .06), 6.0 * math.sin(a + .06), rr.uniform(3, 6.5)), .4, .3)
        for k in range(7):
            a = 6.283 * k / 7
            x, y = c[0] + 8.0 * math.cos(a), c[1] + 7.5 * math.sin(a)
            if abs(x) < 10.2:
                continue
            rock('bazalt3' if k % 2 else 'bazalt2', (x, y, ground(x, y) + .3), (rr.uniform(1.4, 2.6), rr.uniform(1.3, 2.2), rr.uniform(1, 2.2)), 90 + k + s, 9)
        LIGHTS.append(((c[0] - s * 5.5, c[1] - 5, 3.0), 130, (1.0, .42, .16)))


# ---------------------------------------------------------------- deck
BROKEN = {5: -4.9, 11: .1, 15: 4.8, 22: -4.9, 26: .1, 30: 4.8}     # planks broken in the middle: over which trunk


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
    w = 2 * SPAN / n - .14
    for i in range(n):
        y = -SPAN + 2 * SPAN * (i + .5) / n
        z = deck_z(y) - .25
        a, b = -HALF - rr.uniform(.0, .8), HALF + rr.uniform(.0, .8)
        if i in (7, 21, 27):          # a plank broken off past the rail
            a = -HALF + 1.0
        if P[1] - 11 < y < P[1] + 9:
            b = HALF + .9
        rot = (deck_slope(y), rr.uniform(-.008, .008), rr.uniform(-.02, .02))
        if i in BROKEN:
            b = max(b, HALF + .5) if BROKEN[i] > 4 else b      # (its short stub reaches the edge's cross trunk)
            # two stubs with splintered ends; the gap lies right over a trunk, less than a step wide (the collision under
            # it is the deck's own ramp, whole)
            m, xm = plank_mat(y), BROKEN[i]
            M = mtx((0, y, z), rot)
            for e, x0 in ((-1, a), (1, b)):
                g = xm + e * 1.15
                ends = [(g + e * rr.uniform(-.5, .9), -w / 2), (g - e * .55, rr.uniform(-.3, .3)), (g + e * rr.uniform(-.2, 1.0), w / 2)]
                hull(m, [(x0, sy * w / 2, sz * .25) for sy in (-1, 1) for sz in (-1, 1)] + [(x, yy, sz * .25) for x, yy in ends for sz in (-1, 1)], M)
        else:
            box(plank_mat(y), ((a + b) / 2, y, z), (b - a, w, .5), rot)
        if land(y) < .4 and i % 2 == 0:
            sx = rr.choice((-1, 1))
            blob('mech', (sx * rr.uniform(5.2, 6.6), y, z + .22), (1.4, .9, .16), 200 + i, 8)
        if land(y) > .72 and i % 3 == 0:
            sx = rr.choice((-1, 1))
            box('zar', (sx * (HALF - .1), y + .8, z + .12), (1.5, .14, .3), rot)
    # mended with boards laid along the way, iron straps over their ends
    for y, x, m in ((-19.5, 2.2, 'deski'), (-7.0, -3.4, 'deski_p'), (12.5, 1.8, 'deski2'), (24.0, -2.6, 'deski_w')):
        rot = (deck_slope(y), 0, 0)
        box(m, (x, y, deck_z(y) + .06), (1.7, 5.4, .3), rot)
        for d in (-2.1, 2.1):
            box('metal', (x, y + d, deck_z(y) + .16 + d * math.tan(deck_slope(y))), (2.1, .4, .22), rot)
    # half planks still hanging from the edge by a rope
    for sx, y in ((-1, -13.8), (-1, 4.6), (1, 20.9)):
        z = deck_z(y)
        rope('lina2', [(sx * 6.6, y, z - .3), (sx * 6.7, y + .1, z - 5.0)], .13, 3)
        box('deski2', (sx * 6.7, y + .1, z - 6.6), (1.5, .4, 4.2), (.12, .25, .4))
    # the landings on both terraces, a sill trunk under each end of the span
    for s in (-1, 1):
        for i in range(7):
            y = s * (SPAN + .9 + i * 1.75)
            ww = rr.uniform(6.7, 7.5)
            box(plank_mat(y), (rr.uniform(-.2, .2), y, -.2), (2 * ww, 1.6, .5), (0, 0, rr.uniform(-.02, .02)))
        for sx in (-1, 1):       # the bearers they are nailed to
            boxr('belki' if s < 0 else 'wegiel2', sx * 5.6 - .5, sx * 5.6 + .5, min(s * 31, s * 43.2), max(s * 31, s * 43.2), -1.3, -.3)
        limb('belki', (-9.6, s * (SPAN + .1), -1.0), (9.6, s * (SPAN + .1), -1.0), .95, .85, 8)
        limb('belki', (-9.2, s * (SPAN - 1.6), -2.0), (9.0, s * (SPAN - 1.6), -2.0), .9, .95, 8)
    # three whole trunks under the planks, cross trunks sticking out where the suspender ropes tie
    ys = [-SPAN + 2 * SPAN * i / 8 for i in range(9)]
    for x in (-4.9, 0.1, 4.8):
        for i in range(8):
            m = 'kora2' if land(ys[i]) < .45 else ('drewno' if land(ys[i]) < .65 else 'wegiel2')
            limb(m, (x, ys[i] - .3, deck_z(ys[i]) - 1.35), (x + .1, ys[i + 1] + .3, deck_z(ys[i + 1]) - 1.35), .88, .80, 6)
    for y in CROSS:
        limb('belki' if land(y) < .6 else 'wegiel', (-8.9, y, deck_z(y) - .95), (8.9 if not on_plateau(y) else 7.6, y, deck_z(y) - .95), .5, .46, 6)


CROSS = [-26.5 + 5.3 * i for i in range(11)]


def on_plateau(y):
    return P[1] - 9.5 < y < P[1] + 8.5


# ---------------------------------------------------------------- cables, suspenders, rails, nets, stays, pennants
CABLE_MID = 5.4     # (9 over the deck: out of the camera's way on to the landing)


def cable_pt(sx, y):
    s = -1 if y < 0 else 1
    T = saddle(TOWERS if s < 0 else SPIRES, sx)
    q = y / T.y
    return Vector((sx * 8.3 + (T.x - sx * 8.3) * q * q, y, CABLE_MID + (T.z - CABLE_MID) * q * q))


def twisted(m, pts, r, step=.62):
    """A laid rope: three strands, their twist seen as it runs."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((0, 1, 0))
        a = t.cross(up).normalized()
        b = a.cross(t).normalized()
        rings.append([p + (a * math.cos(math.pi * k / 3 + i * step) + b * math.sin(math.pi * k / 3 + i * step)) * r * (1.12 if k % 2 else .74) for k in range(6)])
    for A, B in zip(rings[:-1], rings[1:]):
        strip(m, A, B)


def link(m, p, t, side, L, W, r, n=6):
    """One iron link of length L (along t) and width W (along `side`), its bar r thick, three-sided."""
    p, t = Vector(p), Vector(t).normalized()
    side = (Vector(side) - t * Vector(side).dot(t)).normalized()
    nrm = t.cross(side)
    rings = []
    for k in range(n):
        a = 2 * math.pi * (k + (.5 if n == 6 else 0)) / n
        d = t * math.cos(a) * (L / 2 - r) / (math.cos(math.pi / 6) if n == 6 else 1) + side * math.sin(a) * (W / 2 - r)
        e = (t * math.cos(a) + side * math.sin(a)).normalized()
        rings.append([p + d + e * r * math.cos(2.0944 * j) + nrm * r * math.sin(2.0944 * j) for j in range(3)])
    for k in range(n):
        strip(m, rings[k], rings[(k + 1) % n])


def ironchain(m, pts, L, W, r, n=6):
    """Links along the points, every other one turned; each reaches into its neighbours."""
    pts = [Vector(p) for p in pts]
    ds = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        ds.append(ds[-1] + (b - a).length)
    cnt = max(1, round(ds[-1] / (L - 2.6 * r)))
    for k in range(cnt):
        s = ds[-1] * (k + .5) / cnt
        i = max(j for j in range(len(ds)) if ds[j] <= s)
        i = min(i, len(pts) - 2)
        t = pts[i + 1] - pts[i]
        p = pts[i] + t * ((s - ds[i]) / t.length)
        h = t.cross(Vector((0, 0, 1)))
        h = h if h.length > .1 else Vector((1, 0, 0))
        h.normalize()
        v = t.normalized().cross(h)
        link(m, p, t, (h + v) if k % 2 else (h - v), max(L, ds[-1] / cnt + 2.4 * r), W, r, n)


def ropes():
    global G
    G = 'liny'
    rr = random.Random(13)
    for sx in (-1, 1):
        ya, yb = saddle(TOWERS, sx).y, saddle(SPIRES, sx).y
        # the forest's half of the great cable is a laid rope as thick as a man, the burnt land's half iron
        twisted('lina', [cable_pt(sx, ya + (.6 - ya) * i / 21) for i in range(22)], .66, .6)
        ironchain('metal', [cable_pt(sx, 1.4 + (yb - 1.4) * i / 14) for i in range(15)], 6.0, 2.3, .4)
        # the shackle they meet in: an iron clamp round the rope's bound end
        a, b = cable_pt(sx, -1.6), cable_pt(sx, 1.0)
        limb('metal', a, b, .95, .95, 7)
        limb('lina2', cable_pt(sx, -3.4), a, .84, .9, 7)
        link('metal', cable_pt(sx, 1.7), (0, 1, 0), (1, 0, .2), 2.6, 2.2, .36)
        for y in CROSS:
            if sx > 0 and on_plateau(y):
                continue
            top = cable_pt(sx, y)
            bot = Vector((sx * 8.2, y, deck_z(y) - .9))
            if y < 1:
                rope('lina2', [top, bot], .2, 3)
                cyl('lina', (bot.x, bot.y, bot.z + .5), .5, .8, 5)
            else:
                rope('metal', [top, bot], .15, 3)
        # back stays to boulder anchors on the terraces
        T = saddle(TOWERS, sx)
        A = Vector((sx * 23.5, -63.0, 1.6))
        twisted('lina', sagged(T, A, 1.6, 13), .5, .7)
        rope('lina2', sagged(T - Vector((0, 0, 2.2)), A + Vector((sx * 1.8, 3.0, -.8)), 2.2, 6), .24, 4)
        coil('lina2', (A.x, A.y, .7), 2.0, 2, .35, .7, 8)
        T = saddle(SPIRES, sx)
        A = Vector((sx * 23.5, 63.0, 1.8))
        # (a forged rod in three lengths with an eye at each joint: chains only where they carry the deck)
        pts = sagged(T, A, 1.2, 6)
        rope('metal', pts, .3, 5)
        for q, e in ((pts[2], pts[3]), (pts[4], pts[5])):
            limb('metal', q - (e - q).normalized() * .9, q + (e - q).normalized() * .9, .55, .55, 6)
    # rails: posts leaning out; the forest's of rope with short ties, the burnt land's of forged bars
    for sx in (-1, 1):
        ys = [-38.0, -31.0] + [-31 + 5.17 * i for i in range(1, 12)] + [31.0, 38.0]
        for i, y in enumerate(ys):
            if sx > 0 and P[1] - 8.6 < y < P[1] + 7.6:
                continue
            z = deck_z(y)
            m = 'belki' if land(y) < .5 else 'wegiel2'
            limb(m, (sx * 7.35, y, z - .9), (sx * 7.98, y, z + 4.55), .46, .36, 5)
            if y < 1:
                cyl('lina', (sx * 7.93, y, z + 3.85), .6, .55, 5)
            else:
                cyl('metal', (sx * 7.93, y, z + 3.9), .54, .4, 5)
        for i in range(len(ys) - 1):
            a, b = ys[i], ys[i + 1]
            if sx > 0 and not (b <= P[1] - 6 or a >= P[1] + 5):
                continue
            za, zb = deck_z(a), deck_z(b)

            def at(t, h, sag=.35):
                y = a + (b - a) * t
                return Vector((sx * (7.35 + .13 * h), y, za + (zb - za) * t + h - sag * 4 * t * (1 - t)))
            if (a + b) / 2 < 0:
                rope('lina', [at(t, 4.2) for t in (0, .33, .67, 1)], .3, 5)
                rope('lina2', [at(t, 2.0) for t in (0, .5, 1)], .2, 4)
                for t in (.33, .67):
                    rope('lina2', [at(t, 4.2), at(t, -.25, 0)], .11, 3)
            else:
                # the burnt land's: a hand-thick bar, a thinner one under it, one stay between the posts
                rope('metal', [at(t, 4.1, .2) for t in (0, .5, 1)], .24, 5)
                rope('metal', [at(t, 2.0, .2) for t in (0, .5, 1)], .16, 4)
                rope('metal', [at(.5, 4.0, .2), at(.5, -.25, 0)], .12, 3)
    # frayed ends hanging from the cables
    for k, (sx, y) in enumerate(((-1, -17), (1, -22))):
        p = cable_pt(sx, y)
        q = p + Vector((sx * .3, rr.uniform(-.5, .5), -rr.uniform(3, 6)))
        rope('lina2', [p, p.lerp(q, .5) + Vector((sx * .25, 0, 0)), q], .15, 4)
        frayed('lina2', q, (0, 0, -1), 1.0, k)
    # a few long weathered cloths knotted to the cables, torn off below: the travellers' thanks for a crossing
    G = 'proporce'
    for sx, y, m, L in ((-1, -27, 'p_ziel', 8.0), (1, -24.5, 'p_krem', 6.5), (-1, -14.5, 'p_krem', 4.6), (1, -14.0, 'p_ziel', 5.0),
                        (-1, 19, 'p_rdza', 4.6), (-1, 28.5, 'p_rdza', 8.0), (1, 27.0, 'p_rdza', 7.0)):
        p = cable_pt(sx, y)
        t = (cable_pt(sx, y + .5) - p).normalized()
        out = Vector((sx * .5, 0, 0))
        w = .95
        rows = [[p + t * (e * w * (1 - .1 * j) + .35 * math.sin(j * 1.3 + y)) + out * (.6 * math.sin(j * 1.1)) + Vector((0, 0, .7 - L * j / 4 + (rr.uniform(-.6, .5) if j == 4 else 0)))
                 for e in (-1, 0, 1)] for j in range(5)]
        for d in (-.06, .06):
            for A, B in zip(rows[:-1], rows[1:]):
                for q in range(2):
                    f = [v + Vector((d * sx, 0, 0)) for v in (A[q], A[q + 1], B[q + 1], B[q])]
                    poly(m, f if d < 0 else f[::-1])
        coil('lina2', (p.x, p.y, p.z), .72, 1, .2, .5)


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
    for k in range(13):
        a = 6.283 * k / 13
        ca, sa = math.cos(a), math.sin(a)
        dusk = sa < .1
        z1 = rr.uniform(-22, -8)
        r1 = rr.uniform(2.2, 3.4)
        if abs(math.degrees(a) - LADDER) < 16:      # the ladder's side stays sheer
            continue
        if dusk:
            crag(('lupek', 'lupek2', 'lupek3'), (P[0] + 8.6 * ca, P[1] + 7.4 * sa, -51), r1 * 1.25, 51 + z1, (2.4 * ca, 2.2 * sa), 300 + k, 6, 3, .55)
            if k % 2:
                blob('mech', (P[0] + 11 * ca, P[1] + 9.8 * sa, z1 + .4), (2.0, 1.8, .7), 320 + k, 8)
        else:
            x, y = P[0] + 8.6 * ca, P[1] + 7.4 * sa
            limb('bazalt' if k % 2 else 'bazalt3', (x, y, -51), (x + 2.4 * ca, y + 2.2 * sa, z1), r1 * 1.1, r1 * .85, 6)
            if k % 2:
                hull('popiol', [(x + 2.4 * ca + r1 * .7 * math.cos(q), y + 2.2 * sa + r1 * .7 * math.sin(q), z1 + d) for q in (0, 1.25, 2.5, 3.8, 5) for d in (-.3, .35)])
    # the plateau: a dark cap, on it the landing's old paving in two rings round a hub, the joints a hand deep
    cap = [(P[0] + 13.9 * rr.uniform(.97, 1.03) * math.cos(6.283 * k / 14), P[1] + 12.8 * rr.uniform(.97, 1.03) * math.sin(6.283 * k / 14)) for k in range(14)]
    hull('lupek2', [(x, y, PLAT - .22) for x, y in cap] + [(P[0] + (x - P[0]) * 1.02, P[1] + (y - P[1]) * 1.02, PLAT - 1.8) for x, y in cap])

    def slab(ps, m, top):
        b = [(x, y, PLAT - .3) for x, y in ps]
        t = [(x, y, PLAT + top) for x, y in ps]
        poly(m, t)
        strip(m, b, b[1:] + b[:1]) if False else None
        for i in range(len(ps)):
            j = (i + 1) % len(ps)
            poly(m, [b[i], b[j], t[j], t[i]])
    for r0, r1, n, off in ((0, 3.0, 1, 0), (3.2, 7.0, 9, .2), (7.2, 11.6, 14, .05)):
        for k in range(n):
            if n == 1:
                ps = [(P[0] + r1 * math.cos(6.283 * j / 9), P[1] + r1 * math.sin(6.283 * j / 9)) for j in range(9)]
            else:
                g = .1 / r1 * 1.4
                a0, a1 = off + 6.283 * k / n + g + rr.uniform(0, .03), off + 6.283 * (k + 1) / n - g - rr.uniform(0, .03)
                ps = [(P[0] + r * math.cos(a), P[1] + r * .95 * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1 * 1.01, (a0 + a1) / 2), (r1, a1), (r0, a1))]
            my = sum(p[1] for p in ps) / len(ps)
            if n == 14 and k in (3, 9):       # lost
                blob('mech2' if my < P[1] else 'popiol', (sum(p[0] for p in ps) / 5, my, PLAT - .2), (1.8, 1.7, .32), 390 + k, 9)
                continue
            m = ('lupek', 'lupek3', 'lupek')[k % 3] if my < P[1] - 1 else ('bazalt2', 'lupek2', 'bazalt2')[k % 3]
            slab(ps, m, rr.uniform(-.03, .07))
    # the plank apron from the deck, its bearers let into the rock
    for i in range(5):
        box('deski' if i % 2 else 'deski_p', (8.6 + i * 1.35, P[1] - .5, PLAT + .06), (1.25, rr.uniform(12.5, 14), .3), (0, 0, rr.uniform(-.03, .03)))
    for y in (-3.4, 2.0, 7.2):
        limb('belki', (7.0, y, PLAT - .55), (16.0, y, PLAT - .75), .5, .5, 6)
    # the parapet: a low course and merlons on it, broken here and there; none where the needles close the rim, where
    # the steps climb and towards the deck; a low sill at the head of the ladder up from the stream
    for k, deg in enumerate(range(-139, 146, 11)):
        if -78 < deg < 6 or 30 < deg < 44:      # (there the great needle's foot stands in the rim)
            continue
        a = math.radians(deg)
        if abs(deg - LADDER) < 6:
            h = 3.1
        else:
            h = 1.7 if k % 2 else (4.0 if rr.random() < .75 else 2.6)
        x, y = P[0] + 12.75 * math.cos(a), P[1] + 12.3 * math.sin(a)
        m = ('lupek', 'lupek2')[k % 2] if deg < 0 else ('bazalt2', 'bazalt')[k % 2]
        with place((x, y, PLAT), rz=a - math.pi / 2):
            t = rr.uniform(-.12, .12)
            hull(m, [(sx * 1.36, sy * .85, -2.6) for sx in (-1, 1) for sy in (-1, 1)] +
                 [(sx * 1.3, sy * .72, h + sx * t * (3 if h == 2.6 else 1)) for sx in (-1, 1) for sy in (-1, 1)])
            if h > 3.5:
                hull('lupek3' if deg < 0 else 'popiol', [(sx * 1.42, sy * .9, h - .15 + d) for sx in (-1, 1) for sy in (-1, 1) for d in (0, .4)])
    # the two gate piers where the apron comes on to the rock, on corbels out of its side; the northern one is broken
    for sy, y, h in ((-1, -7.0, 8.6), (1, 11.3, 5.0)):
        x = 10.6
        m = ('lupek', 'lupek2', 'lupek3') if sy < 0 else ('bazalt', 'bazalt2', 'popiol')
        hull(m[1], [(x + a, y + b, PLAT - .6) for a in (-1.7, 1.9) for b in (-1.7, 1.7)] + [(x + 5 + a, y * .62 + 1.0 + b, PLAT - 8.5) for a in (-.6, 1) for b in (-1, 1)])
        z = PLAT - .6
        for j in range(3):
            hh = (h + .6) / 3
            q = 1.62 - .12 * j
            hull(m[j % 2], [(x + a * q, y + b * q, z + d) for a in (-1, 1) for b in (-1, 1) for d in (0, hh * .93)] +
                 [(x + a * q * .93, y + b * q * .93, z + hh + (.0 if sy < 0 or j < 2 else (a + b) * .55)) for a in (-1, 1) for b in (-1, 1)])
            z += hh
        if sy < 0:
            hull(m[2], [(x + a * 1.75, y + b * 1.75, z + d) for a in (-1, 1) for b in (-1, 1) for d in (-.1, .45)])
            cyl('metal', (x, y, z + .3), .75, .8, 7, 1.2)
            flame((x, y, z + .8), 1.25)
            LIGHTS.append(((x, y, z + 2.2), 420, (1.0, .56, .26)))
        for q in range(3):       # carved notches towards the deck
            box('lupek2' if sy < 0 else 'bazalt3', (x - 1.56 + .03 * q, y, PLAT + 1.6 + q * 1.1), (.24, 1.7 - q * .3, .42))
    # the needles: two great leaning spikes behind the plateau, seamed, their feet in fallen blocks
    for i, (dx, dy, z0, r, h, lean, seed, n, st, top) in enumerate(((11.0, 9.2, -13, 5.2, 45, (6.0, 2.0), 351, 7, 5, .12), (4.6, 12.2, -11, 3.2, 24, (1.5, 2.6), 352, 6, 3, .15),
                                                                    (16.0, 3.6, -12, 3.6, 26, (4.2, .6), 353, 6, 3, .18))):
        crag((('bazalt', 'bazalt2', 'bazalt3'), ('bazalt3', 'bazalt2'), ('lupek2', 'lupek'))[i], (P[0] + dx, P[1] + dy, z0), r, h, lean, seed, n, st, top)
        for q in range(1):
            a = rr.uniform(3.6, 4.8)
            rock('bazalt2' if i < 2 else 'lupek', (P[0] + dx + r * .8 * math.cos(a), P[1] + dy + r * .8 * math.sin(a), PLAT + .3), (1.2, 1.0, 1.1), 356 + i * 3 + q, 9)
    # the watch turret on its horn of rock: a round stone floor inside merlons, stone steps along the south-east rim
    LX, LY, LZ = P[0] + 13.2, P[1] - 5.5, 2.6
    crag(('lupek2', 'lupek', 'lupek2'), (LX - 2.6, LY + 1.0, -30), 5.0, 28.6, (2.6, -1.0), 354, 8, 4, .92)
    ring = lambda q, z, n=11: [(LX + q * math.cos(6.283 * j / n), LY + q * math.sin(6.283 * j / n), z) for j in range(n)]
    hull('lupek2', ring(4.4, -3.4) + ring(5.3, LZ - 1.0) + ring(5.3, LZ - .25))
    hull('lupek', ring(5.0, LZ - .4) + ring(4.9, LZ + .3))
    n = 9
    for i in range(n):
        t = (i + .5) / n
        x = P[0] - 1.5 + (LX - 3.6 - P[0] + 1.5) * t
        y = P[1] - 10.4 + 4.2 * t * t
        z = PLAT + (LZ + .3 - PLAT) * (i + 1) / n
        box('lupek3' if i % 2 else 'lupek', (x, y, (z + PLAT - 1.2) / 2), (1.5, 4.2, z - PLAT + 1.2), (0, 0, .3 * t))
    for k in range(10):
        a = math.radians(-122 + k * 22.5)
        h = (3.4, 1.5)[k % 2] if k != 6 else 2.2
        with place((LX + 4.95 * math.cos(a), LY + 4.95 * math.sin(a), LZ), rz=a - math.pi / 2):
            hull(('lupek2', 'lupek')[k % 2] if a < .3 else ('bazalt', 'bazalt2')[k % 2],
                 [(sx * 1.02, sy * .55, -.8) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * .95, sy * .48, .3 + h + sx * (.4 if k == 6 else .05)) for sx in (-1, 1) for sy in (-1, 1)])
    # the watch fire: an iron bowl on a stone drum
    cyl('lupek2', (LX + 1.6, LY + 1.2, LZ + .2), 1.0, 1.8, 7, .8)
    cyl('metal', (LX + 1.6, LY + 1.2, LZ + 2.0), .8, .7, 7, 1.25)
    flame((LX + 1.6, LY + 1.2, LZ + 2.6), 1.4)
    LIGHTS.append(((LX + 1.6, LY + 1.2, LZ + 4.2), 700, (1.0, .56, .26)))
    # the garrison's leavings along the north rim: a cold hearth, a bedroll, throwing stones in a heap, a crate and a barrel
    x, y = P[0] + 5.5, P[1] + 7.0
    for k in range(7):
        a = 6.283 * k / 7
        rock('lupek2', (x - 6 + 1.2 * math.cos(a), y + .6 + 1.2 * math.sin(a), PLAT + .05), (.65, .55, .5), 370 + k, 7)
    cyl('wegiel', (x - 6, y + .6, PLAT - .1), .9, .35, 6, .6)
    cyl('ciern', (x + 2.2, y - 2.8, PLAT + .5), .5, 2.6, 7, None, (math.pi / 2, 0, .8))
    for q, r in ((5, 1.25), (3, .6), (1, 0)):
        for j in range(q):
            a = 6.283 * j / q + q
            rock('lupek3', (P[0] + 9.3 + r * math.cos(a), P[1] + 1.6 + r * math.sin(a), PLAT + (.35, .95, 1.5)[(5, 3, 1).index(q)]), (.9, .85, .8), 380 + q + j, 7)
    crate((x - .4, y + 1.6, PLAT + 1.0), 2.0, .5)
    barrel((x - 2.7, y + 2.3, PLAT), 2.6, 1.0)
    # the ladder down to the stream: two poles in three spliced lengths, iron staples into the rock, rungs
    a = math.radians(LADDER)
    with place((P[0], P[1], 0), rz=a):
        z0, z1 = -50.2, PLAT + 4.3
        for sy in (-1, 1):
            for j in range(3):
                za, zb = z0 + (z1 - z0) * j / 3, z0 + (z1 - z0) * (j + 1) / 3
                limb('belki' if j % 2 else 'drewno', (LADDER_R + .1 * (j % 2), sy * 1.05, za - .8), (LADDER_R + .1 * (j % 2), sy * 1.0, zb + .8), .24, .22, 5)
                coil('lina2', (LADDER_R, sy * 1.02, zb - .1), .3, 1, .16, 1.0) if j < 2 else None
        for i in range(int((z1 - 1.2 - z0) / 1.75)):
            z = z0 + 1.6 + i * 1.75
            rope('deski' if i % 3 else 'deski_p', [(LADDER_R, -1.25, z), (LADDER_R, 1.25, z)], .2, 3)
        for z, sy in ((-44, -1), (-36, 1), (-26, -1), (-16, 1), (-5.0, -1), (-5.0, 1)):
            if 1:
                beam('metal', (4.0, sy * 1.0, z), (LADDER_R + .2, sy * 1.0, z), .26)


LADDER, LADDER_R = 120.0, 14.4       # the way back up from the chasm's floor: at this side of the pinnacle, so far out


def post_lantern(x, y, z, h=5.0, m='belki', s=1.15):
    """A lantern standing on top of a stout post (nothing hangs)."""
    limb(m, (x, y, z - .8), (x, y, z + h), .42, .32, 6)
    cyl('metal', (x, y, z + h - .1), .5, .25, 6, .72)
    lantern((x, y, z + h + .75 * s), s)


# ---------------------------------------------------------------- the old bridge, torn in two
def wall_y(x, s, z):
    """y where the chasm's wall on side s passes the height z at x, on the game's ground"""
    y0 = .14 * x
    y = y0 + s * 9
    while abs(y - y0) < 45 and ground(x, y) < z:
        y += s * .25
    return y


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
            rope('lina2', pts, .32, 4)
            frayed('lina2', pts[-1], (0, -s * .3, -1), 1.5, int(x) + s)
        # planks still tied between them, slumped against the wall
        n = int(depth / 1.75)
        for i in range(n):
            z = -1.2 - i * 1.75
            if i % 6 == 4 or (i > 9 and i % 4 == 1):
                continue
            y = face(X, s, z) - s * (1.4 + .04 * -z)
            old_plank((X + rr.uniform(-.3, .3), y, z), rr.uniform(7.4, 8.6), (s * -1.19, rr.uniform(-.14, .14) * (1 + i * .12), rr.uniform(-.06, .06)), mats[i % 2])
    # two ropes still reach across, a few planks caught on them
    A, B = (X - 3.2, rim(X, -1) - 2.4, 1.4), (X - 3.0, rim(X, 1) + 2.4, 1.4)
    C, D = (X + 3.2, rim(X, -1) - 2.4, 1.0), (X + 3.0, rim(X, 1) + 2.4, 1.0)
    pa, pb = sagged(A, B, 15.5, 16), sagged(C, D, 17.5, 16)
    rope('lina2', pa[::2], .32, 4)
    rope('lina2', pb[:11:2], .32, 4)       # snapped past the middle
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
    limb('wegiel2', (X + 3, rim(X, 1) + 1.6, -1.6), (X + 4.0, rim(X, 1) - .6, 3.0), .4, .2, 6)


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
            hull(m, [(s * .42 * math.cos(6.283 * j / 7), d, s * .42 * math.sin(6.283 * j / 7)) for j in range(7) for d in (-.12, .1)])
            0 and hull('rzezba', [(s * .16 * math.cos(6.283 * j / 5), d, s * .16 * math.sin(6.283 * j / 5)) for j in range(5) for d in (-.18, .1)])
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
        cyl('metal', (3.2, 2.2, 18.5), .95, .8, 7, .2)
        # bench, barrel, firewood by the wall
        barrel((-6.9, -4.6, 0), 3.0, 1.15)
        for k in range(7):
            limb('kora', (6.9 + (k % 3) * .9 + (k // 3) * .3, -3.2, .42 + (k // 3) * .7), (6.9 + (k % 3) * .9 + (k // 3) * .3, .2, .42 + (k // 3) * .7), .44, .42, 6)
    # the great toll board by the road, leaning back on struts
    with place((-17.5, -63.0, 0), rz=math.radians(24), rx=-.10):
        for x in (-2.9, 2.9):
            limb('belki', (x, 0, -1), (x * 1.04, 0, 7.4), .5, .4, 6)
        for i in range(5):
            boxr('deski' if i % 2 else 'deski2', -3.7 - .2 * (i % 2), 3.7 + .15 * (i % 3), -.62, -.32, 2.3 + i * 1.16, 3.4 + i * 1.16)
        hull('dach', [(sx * 4.3, y, z) for sx in (-1, 1) for y, z in ((-1.4, 7.9), (.8, 7.9), (-.3, 9.2))])
        for row in range(3):         # the toll: so many coins for a walker, a horse, a cart
            z = 6.75 - row * 1.5
            for j in range(row + 1):
                glyph('moneta', (2.5 - j * 1.35, -.74, z), 1.1, 'mosiadz')
            for j in range(1 + row):
                boxr('p_krem', -2.9 + j * .55, -2.62 + j * .55, -.8, -.6, z - .5, z + .5)
    G = 'dzwony'
    great_horn(19.0, -59.5, math.radians(70), ('lupek2', 'lupek'))
    great_horn(-18.5, 57.0, math.radians(-80), ('bazalt', 'bazalt2'))
    for (x, y) in ((-14.8, -50.5), (14.6, -50.5), (14.4, -72.0), (-14.4, -75.0)):
        post_lantern(x, y, 0)
    for (x, y) in ((14.4, 50.0), (-14.6, 70.0)):
        post_lantern(x, y, 0, 5.0, 'wegiel2')


def great_horn(x, y, rz, m):
    """A bronze-bound warning horn as long as a man, lying in two stone cradles."""
    z0 = ground(x, y)
    with place((x, y, z0), rz=rz):
        for px, h in ((-1.5, 1.7), (2.0, 2.5)):
            hull(m[0], [(px + a * .85, b * 1.15, -.8) for a in (-1, 1) for b in (-1, 1)] + [(px + a * .6, b * .95, h) for a in (-1, 1) for b in (-1, 1)])
            for b in (-1, 1):
                hull(m[1], [(px + a * .55, b * q, h + d) for a in (-1, 1) for q, d in ((.35, -.3), (1.0, -.3), (.8, .95), (1.0, .95))])
        pts = [Vector(p) for p in ((-4.4, 0, 3.3), (-3.0, 0, 2.35), (-1.4, 0, 2.15), (.6, 0, 2.4), (2.4, 0, 3.05), (4.2, 0, 4.2), (5.0, 0, 4.9))]
        rs = (.16, .26, .42, .6, .82, 1.15, 1.6)
        for i in range(6):
            limb('kosc' if i % 2 == 0 or i > 4 else 'rzezba2', pts[i], pts[i + 1], rs[i], rs[i + 1], 7)
        for i in (2, 4):
            d = (pts[i + 1] - pts[i]).normalized() * .3
            limb('mosiadz', pts[i] - d, pts[i] + d, rs[i] * 1.18, rs[i] * 1.25, 8)
        d = (pts[6] - pts[5]).normalized()
        limb('wegiel', pts[6] - d * .1, pts[6] + d * .06, 1.35, 1.35, 8)


# ---------------------------------------------------------------- the Duskwood end: spruces, roots, moss, ferns
def spruce(x, y, h, seed, z0=0.0):
    rr = random.Random(seed)
    lx, ly = rr.uniform(-.04, .04) * h, rr.uniform(-.04, .04) * h
    limb('kora', (x, y, z0 - 1), (x + lx, y + ly, z0 + h * .9), h * .026 + .25, .15, 6)
    n = 5
    for i in range(n):
        t = i / (n - 1)
        z = z0 + h * (.16 + .70 * t)
        r = h * .19 * (1 - t) ** .85 + .7
        th = h * .27 * (1 - .35 * t)
        cx, cy = x + lx * (z - z0) / h, y + ly * (z - z0) / h
        a0 = rr.uniform(0, 6.28)
        m = 'igly2' if i < 2 else ('igly' if i % 2 else 'igly3')
        # a drooping skirt: star-shaped rim, lifted between the boughs
        k = 6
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
        for j in range(2):
            a = rr.uniform(0, 6.28)
            limb('kora2', (x + .5 * math.cos(a), y + .5 * math.sin(a), .8), (x + 3.4 * math.cos(a), y + 3.4 * math.sin(a), -.4), .5, .15, 5)
    # moss cushions, ferns, a fallen trunk, slate outcrops
    for k, (x, y, a, b) in enumerate(((-33, -41, 5, 3.4), (28, -39, 4.4, 3), (34, -61, 5, 3.6), (-20, -66, 4, 3), (22, -52, 3.6, 2.6), (-38, -57, 4, 3), (18, -73, 3.4, 2.4))):
        blob('mech' if k % 2 else 'mech2', (x, y, .1), (a, b, .9), 640 + k, 10)
    for k in range(10):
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
    for k in range(5):
        t = rr.uniform(.35, .9)
        q = b.lerp(p1, t) if k < 2 else p1.lerp(p2, t * .8)
        a = 6.283 * k / 6 + rr.uniform(-.4, .4)
        L = h * rr.uniform(.2, .34)
        m = q + Vector((math.cos(a) * L * .7, math.sin(a) * L * .7, L * .35))
        limb('wegiel', q, m, .022 * h, .012 * h, 4)
        limb('wegiel2', m, m + Vector((math.cos(a + .6) * L * .4, math.sin(a + .6) * L * .4, L * .55)), .012 * h, 0, 3)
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
            r = rr.uniform(1.45, 1.9)
            hh = h * (1 - .09 * j) * rr.uniform(.8, 1.05)
            tx = rr.uniform(-.8, .8)
            cx, cy = x + d * math.cos(a), y + d * math.sin(a)
            g0 = min(ground(cx + e, cy + f) for e in (-1.5, 1.5) for f in (-1.5, 1.5)) - .8
            pts = [(cx + r * math.cos(6.283 * q / 6), cy + r * math.sin(6.283 * q / 6), z)
                   for q in range(6) for z in (g0, hh + tx * math.cos(6.283 * q / 6))]
            hull(('bazalt', 'bazalt2', 'bazalt3')[j % 3], pts)
    for k, (x, y, s) in enumerate(((-29, 47, 3), (30, 37.5, 3.2), (21.5, 56, 2.6), (-24, 58, 2.4), (-31, 38, 2.6), (18, 72, 2.2), (-18, 74, 2.6), (28, 50, 2))):
        g0 = ground(x, y)
        rock('bazalt' if k % 2 else 'bazalt3', (x, y, g0 + .4), (s, s * .8, s * .8), 700 + k, 12)
        blob('popiol', (x + s * .7, y + .6 * s, ground(x + s * .7, y + .6 * s) + .05), (s * 1.3, s, .5), 720 + k, 10)
    # ground cracks: a charred lip with embers in it
    for k, (x, y, rz, n) in enumerate(((-24, 43, .4, 4), (25, 44, 2.2, 4), (20.5, 67, 1.1, 4), (-26, 68, 2.6, 5), (33, 54, .2, 4))):
        p = Vector((x, y, .1))
        for j in range(n):
            q = p + Vector((math.cos(rz) * 1.9, math.sin(rz) * 1.9, 0))
            p.z, q.z = ground(p.x, p.y) + .1, ground(q.x, q.y) + .1
            beam('wegiel', p - Vector((0, 0, .08)), q - Vector((0, 0, .08)), .4, 1.15)
            beam('zar', p + Vector((0, 0, .06)), q + Vector((0, 0, .06)), .3, .46 - .04 * j)
            p = q
            rz += rr.uniform(-.75, .75)
        LIGHTS.append(((x, y, 1.6), 60, (1.0, .4, .14)))
    for k, (x, y, h) in enumerate(((-28, 53.5, 22), (26, 69, 25))):
        charred_tree(x, y, h, 740 + k)
    for k, (x, y, s) in enumerate(((-24, 37.5, 1.5), (23, 36.5, 1.3), (-18.5, 64, 1.1), (24, 60, 1.4))):
        thorn_bush((x, y, ground(x, y) - .1), s * 1.25, 760 + k)


# ---------------------------------------------------------------- the rims and walls: rocks, ledges, rope fences
def rims():
    global G
    G = 'skaly'
    rr = random.Random(12)
    for s, mats in ((-1, ('lupek', 'lupek2', 'lupek3')), (1, ('bazalt', 'bazalt2', 'bazalt3'))):
        # boulders along the lip, bedded in the ground
        for x in (-44, -38, -19.5, 21, 26, 33, 39.5, 45):
            x += rr.uniform(-1, 1)
            y = rim(x, s) + s * .9
            rock(mats[rr.randrange(3)], (x, y, ground(x, y) + .1), (rr.uniform(2.2, 3.4), rr.uniform(1.6, 2.4), rr.uniform(1.4, 2.6)), 800 + int(x * 3) + s, 10)
        # posts and a rope along the open rim either side of the towers
        for sx in (-1, 1):
            prev = None
            for x in ((22, 28.5, 35, 41.5) if sx > 0 else (-33, -38, -43)):
                y = rim(x, s) + s * 2.4
                g0 = ground(x, y)
                limb('belki' if s < 0 else 'wegiel2', (x, y, g0 - .8), (x + rr.uniform(-.3, .3), y - s * .2, g0 + 3.5), .4, .3, 5)
                q = Vector((x, y - s * .2, g0 + 3.2))
                if prev:
                    rope('lina2' if s < 0 else 'metal', sagged(prev, q, .5, 2), .22, 3)
                prev = q
    # the anchors of the back stays: boulders, an iron ring let into each
    for sx in (-1, 1):
        for s, m in ((-1, 'lupek2'), (1, 'bazalt')):
            x, y = sx * 23.5, s * 63.0
            rock(m, (x, y, ground(x, y) + .5), (2.7, 2.5, 2.4), 862 + sx - s, 12)
            link('metal', (x, y - s * .3, ground(x, y) + 2.9), (0, -s, 1), (1, 0, 0), 2.6, 2.2, .3)
    # the forest's wall: slabs of slate bedded in the slope, each a ledge with moss, thicker below
    n = 0
    for x0 in range(-50, 53, 7):
        for zt in (-7.0, -21.0, -35.0):
            x = x0 + rr.uniform(-2, 2) + (3.5 if n % 2 else 0)
            z = zt + rr.uniform(-2.5, 2.5)
            n += 1
            if (abs(x) < 11 and z > -8) or 9 < x < 34 and z < -30:
                continue
            y = wall_y(x, -1, z)
            w, d, h = rr.uniform(3.2, 5.2), rr.uniform(1.8, 2.8), rr.uniform(4.0, 7.5)
            t = rr.uniform(-.8, .8)
            top = [(x + a * w, y - 2.6, z + .4 + a * t) for a in (-1, 1)] + [(x + a * w * .8 + rr.uniform(-.5, .5), y + d * rr.uniform(.6, 1), z + a * t) for a in (-1, 0, 1)]
            bot = [(x + a * w * 1.0, wall_y(x + a * w, -1, z - h) - 2.0, z - h) for a in (-1, 1)] + [(x + a * w * .7, wall_y(x, -1, z - h) + .5, z - h) for a in (-1, 1)]
            hull(('lupek', 'lupek2', 'lupek3')[n % 3] if n % 9 else 'lupek2', top + bot)
            if n % 3 == 0:
                blob('mech' if n % 2 else 'mech2', (x + rr.uniform(-1, 1), y + .1, z + .35), (w * .6, 1.5, .55), 830 + n, 9)
    # the burnt land's wall: basalt columns standing upright in it, their feet inside the slope, step above step
    n = 0
    for x0 in range(-52, 53, 8):
        for zt in (-5.0, -15.5, -27.5):
            n += 1
            x = x0 + rr.uniform(-1.2, 1.2) + (3 if n % 2 else 0)
            z = zt + rr.uniform(-2, 2)
            if (abs(x) < 11 and z > -8) or any(abs(x - q) < 4.6 for q, _ in SEAMS) or (-24 < x < -1 and -30 < z < -10) or (9 < x < 34 and z < -28) or (abs(x + 27) < 5):
                continue
            for q in range(3):
                r = rr.uniform(1.6, 2.3)
                xx = x + (q - 1) * r * 1.62
                zz = z - (0, 1.6, 3.4)[(q + n) % 3] - rr.uniform(0, .8)
                yy = wall_y(xx, 1, zz - rr.uniform(3.0, 5.5))
                foot = min(ground(xx, yy - r) - 1.2, zz - 4)
                tx = rr.uniform(-.5, .5)
                r *= 1.12
                ta = [(xx + r * math.cos(1.0472 * j), yy + r * math.sin(1.0472 * j), zz + tx * math.cos(1.0472 * j)) for j in range(6)]
                hull(mats[(n + q) % 3], ta + [(x_, y_, foot) for x_, y_, _ in ta])
            if n % 4 == 0:
                blob('popiol', (x, wall_y(x, 1, z - 4) + .4, z - 1.5), (2.2, 1.8, .8), 850 + n, 9)


SEAMS = ((-43.0, -9.0), (-1.5, -7.0), (42.0, -12.0))    # where lava breaks out of the burnt land's wall: x, z


def rib(m, pts, r0, r1, n=5, soft=True):
    """A bone through the points: one tapering tube, rounded at the tip."""
    pts = [Vector(p) for p in pts]
    fine = [pts[0]]
    for i in range(len(pts) - 1):       # a point between each two, on the curve
        q0, q3 = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 2)]
        if soft:
            fine.append((pts[i] + pts[i + 1]) * .5625 - (q0 + q3) * .0625)
        fine.append(pts[i + 1])
    rings = []
    for i, p in enumerate(fine):
        t = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((.3, 1, .2))).normalized()
        b = a.cross(t).normalized()
        r = r0 + (r1 - r0) * i / (len(fine) - 1)
        rings.append([p + (a * math.cos(6.283 * k / n) + b * math.sin(6.283 * k / n)) * r for k in range(n)])
    for A, B in zip(rings[:-1], rings[1:]):
        strip(m, A, B)
    poly(m, rings[0][::-1])
    poly(m, rings[-1])


def flow(pts, ws, level=False):
    """Lava through the plan points: glowing at its edges, brighter along the middle; its sides go into the ground.
    `level`: a stream, flat across (its surface over the ground under its middle), else a runnel down a wall."""
    prev = None
    for i, (p, w) in enumerate(zip(pts, ws)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        n = Vector((-t.y, t.x))
        z0 = level(p[0]) if callable(level) else ground(p[0], p[1]) + .8
        ring = []
        q = .30 + .16 * math.sin(i * 1.7)
        for e, h in ((-1.3, -1.8), (-1, 0), (-q, .12), (q, .12), (1, 0), (1.3, -1.8)):
            x, y = p[0] + n.x * e * w, p[1] + n.y * e * w
            ring.append((x, y, (z0 if level else ground(x, y) + .7) + h))
        if prev:
            for k in range(5):
                poly('plomien' if k == 2 else ('bazalt3' if level and k in (0, 4) else 'zar'), [prev[k], ring[k], ring[k + 1], prev[k + 1]][::-1])
        prev = ring


def chasm_floor():
    """What a look over the rail finds: lava down the burnt wall and along its foot, the bones of a great wyrm in the
    stream, the first bridge's wreck and its pier under the deck."""
    global G
    G = 'dno'
    rr = random.Random(95)
    # the lava's stream along the foot of Ashen's wall, fed by three seams
    def bed(x):
        return .14 * x + 11.9 + .8 * math.sin(x * .31) + .4 * math.sin(x * .8)

    def skin(x):        # its surface, evened along the way
        return sum(ground(x + d, bed(x + d)) for d in (-6, -3, 0, 3, 6)) / 5 + .85
    xs = [-53 + 3.5 * i for i in range(18)]
    flow([(x, bed(x)) for x in xs], [.7, 1.2] + [1.9 + .5 * math.sin(i * 1.3) for i in range(13)] + [1.7, 1.2, .5], skin)
    for k, (x0, zt) in enumerate(SEAMS):
        y1, y0 = wall_y(x0, 1, zt), .14 * x0 + 12.4
        m = 10
        flow([(x0 + 1.0 * math.sin(i * .9 + k) * (i / m), y1 + (y0 - y1) * i / m) for i in range(m + 1)], [.45 + .75 * (i / m) + .22 * math.sin(i * 2.1) for i in range(m + 1)])
        for i in range(5):          # its black crust either side and the cleft it comes from
            t = (i + .4) / 5
            y = y1 + (y0 - y1) * t
            sx = -1 if i % 2 else 1
            x = x0 + sx * (1.5 + .8 * t)
            rock('bazalt3' if i % 3 else 'wegiel', (x, y, ground(x, y) - .1), (1.5, 1.7, 1.4), 900 + 10 * k + i, 8)
        for sx in (-1, 1):
            hull('bazalt3', [(x0 + sx * a, y1 + b, ground(x0, y1) + c) for a, b, c in ((.5, -1.6, .4), (3.2, -1.4, -1), (.2, .4, 4.6), (2.6, 1.0, 3.0), (.3, 2.4, 4.0), (3.4, 2.4, -1), (.4, -1.2, -2))])
    flow([(x, .14 * x + 12.0 + .5 * math.sin(x * .5)) for x in (35, 38, 41, 44, 47, 50)], [.5, 1.6, 2.1, 1.8, 1.4, .5], True)
    # the crust floating on it in plates, the glow in the cracks between them, and the cooled bank towards the water
    for k in range(24):
        x = -50 + 2.45 * k + rr.uniform(-.5, .5)
        if x > 7:
            x = 38.5 + (k - 23) * -4.0 if k > 21 else 6.0 - (k % 5) * .1
        y = bed(x) + (1.35, -1.25, .15, 1.5, -1.45)[k % 5] + rr.uniform(-.2, .2) if x < 10 else .14 * x + 12.3
        r = (2.0, 1.5, 1.1, 1.7, 2.3)[k % 5] * rr.uniform(.9, 1.15)
        a0 = rr.uniform(0, 6)
        z = skin(x) if x < 10 else ground(x, y) + .8
        tp = [(x + r * rr.uniform(.75, 1.1) * 1.25 * math.cos(a0 + 1.2566 * j), y + r * .5 * rr.uniform(.8, 1.1) * math.sin(a0 + 1.2566 * j), z + .42 + rr.uniform(-.08, .08)) for j in range(5)]
        poly('wegiel', tp)
        for j in range(5):
            e = tp[(j + 1) % 5]
            poly('wegiel', [(tp[j][0], tp[j][1], z - .3), (e[0], e[1], z - .3), e, tp[j]])
    for k in range(20):
        x = -52 + 3.1 * k + rr.uniform(-.8, .8)
        if x > 9.5:
            continue
        y = bed(x) - 3.0 + rr.uniform(-.3, .3)
        rock(('bazalt3', 'bazalt', 'wegiel')[k % 3], (x, y, ground(x, y) + .3), (rr.uniform(1.6, 2.3), rr.uniform(1.0, 1.6), rr.uniform(.9, 1.7)), 930 + k, 9)
    for x in (-40, -20, 0):
        LIGHTS.append(((x, .14 * x + 12.0, -43.0), 1500, (1.0, .38, .12)))
    LIGHTS.append(((42.0, 18.0, -42.0), 900, (1.0, .38, .12)))
    # the wyrm: the skull towards the bridge, the neck and the ribs up the stream
    def fk(P_):
        Q = P_.copy()
        Q[..., 0] = np.abs(P_[..., 0])
        d = R3.ball(P_, (0, 1.0, 3.0), (2.9, 3.6, 2.5))
        d = R3.smin(d, R3.cone(P_, (0, -1.0, 2.7), (0, -8.6, 1.5), 2.25, 1.25), .8)
        d = R3.smin(d, R3.cone(Q, (2.4, -1.2, 4.3), (.9, -5.0, 3.6), .55, .3), .4)          # brow ridges
        d = R3.smin(d, R3.cone(Q, (2.5, -1.5, 2.0), (2.7, 3.6, 2.2), .7, .6), .4)            # cheek arches
        d = R3.cut(d, R3.ball(Q, (2.35, -1.6, 3.25), (1.05, 1.35, .85)), .15)
        d = R3.cut(d, R3.ball(Q, (.85, -9.0, 2.2), (.4, 1.0, .5)), .1)
        d = R3.cut(d, R3.ball(Q, (2.9, 1.7, 3.4), (.9, 1.3, .8)), .2)
        d = R3.cut(d, R3.slab(P_ - np.array((0, -3.5, -.1)), (4, 8, 1.0)), .1)
        return d + .07 * R3.noise(P_, 1.2, 4)
    sk = R3.Shape(fk, (-4, -10.6, .6), (4, 5.2, 6.4), .33, 520)
    M = Matrix.Translation((-13.0, 1.2, -49.0)) @ Euler((-.16, .14, math.radians(74)), 'XYZ').to_matrix().to_4x4() @ Matrix.Scale(1.45, 4)
    sculpt(sk, M, ('rzezba2', 'kosc', 'kosc'))
    old = globals()['XF']
    globals()['XF'] = old @ M
    for sx in (-1, 1):
        rib('kosc', [(sx * 1.9, 3.0, 4.3), (sx * 3.6, 5.6, 5.8), (sx * 4.6, 8.6, 6.2), (sx * 4.7, 11.4, 5.4)], .78, .12, 6)
        for j in range(6):
            limb('kosc', (sx * (1.75 - .13 * j), -3.0 - j * 1.02, 1.3), (sx * (1.85 - .13 * j), -3.1 - j * 1.02, -.5 - .35 * (j in (1, 4))), .3, 0.0, 4)
        rib('kosc', [(sx * 2.7, 3.4, 1.4), (sx * 2.5, -2.0, -.7), (sx * 1.2, -8.2, -.6)], .6, .45, 5)       # the jaw, half in the gravel
    globals()['XF'] = old
    spine = []
    for i in range(14):
        x = -20.5 - 2.35 * i
        y = .14 * x + 1.6 * math.sin(i * .42) - .6
        spine.append(Vector((x, y, ground(x, y) + (1.3 if i < 11 else .6))))
    for i, p in enumerate(spine):
        t = (spine[min(i + 1, 13)] - spine[max(i - 1, 0)]).normalized()
        r = 1.15 * (1 - .04 * i)
        limb('kosc', p - t * 1.4, p + t * 1.4, r, r * .8, 6)
        if 1 <= i <= 10 and i != 9:
            side = Vector((-t.y, t.x, 0))
            q = math.sin(math.pi * (i + .6) / 11.5)
            for sx in (-1, 1):
                w, h = 2.4 + 2.6 * q, 4.0 + 5.6 * q
                full = [p + side * (sx * w * a) + Vector((-.35 * c * h * .3, 0, h * c)) for a, c in ((0, 0), (.72, .16), (1.05, .46), (.98, .78), (.55, 1.04))]
                cut = (i, sx) in ((3, 1), (6, -1), (8, 1))       # snapped off
                rib('kosc', full[:3] if cut else full, .62, .42 if cut else .12, 5, False)
    # the first bridge's pier under the forest's end: courses of great blocks, thrown down to a stump, its blocks about it
    px, py = 1.0, -11.6
    for j, (w, d, z0_, h, yaw) in enumerate(((5.0, 3.6, -51.5, 5.6, .05), (4.5, 3.2, -46.0, 4.2, .0), (4.2, 3.0, -41.9, 3.8, .09))):
        with place((px + .3 * j, py - .4 * j, z0_), rz=yaw):
            for e in (-1, 1):
                hull(('lupek', 'lupek3')[(j + (e > 0)) % 2], [(e * .06 + e * (w if q else 0), b * d, z) for q in (0, 1) for b in (-1, 1) for z in (0, h - (.0 if j < 2 else (1.6 if e > 0 else .2) * (1 if q else .4)))])
    hull('mech2', [(px + .6 + a, py - .8 + b, -38.6 + c) for a, b, c in ((-3.9, -2.6, .2), (-3.6, 2.4, .1), (.2, 2.5, -.2), (.1, -2.6, -.1), (-1.8, 0, .9))])
    for k, (x, y, s) in enumerate(((-6.5, -9.8, 1.9), (14.6, -8.6, 1.6), (6.2, -5.6, 1.3), (-9.6, -12.2, 1.4))):
        with place((x, y, ground(x, y) + s * .5), rz=k * 1.1, rx=.3 * (-1) ** k, ry=.2):
            hull(('lupek3', 'lupek')[k % 2], [(a * s * 1.25, b * s * .9, c * s * .8) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
    # its trunk tower lying across the stream, broken in two, the deck's end still nailed together and leaning on the pier
    limb('kora', (-9.5, -13.0, -44.6), (2.2, 5.0, -47.4), 1.75, 1.35, 9)
    limb('kora2', (3.2, 5.6, -47.8), (9.0, 10.2, -46.4), 1.35, .9, 8)
    for k in range(5):
        a = 6.283 * k / 5
        o = Vector((.8 * math.cos(a), .3 * math.sin(a), .8 * math.sin(a)))
        limb('drewno', Vector((1.9, 4.6, -47.4)) + o, Vector((2.9, 6.4, -47.5)) + o * 1.2, .4, .05, 4)
    A, B = Vector((9.6, -11.6, -39.4)), Vector((9.6, .6, -48.4))
    d = (B - A).normalized()
    slope = math.atan2(d.z, d.y)
    for x in (-2.4, 2.4):
        limb('belki', A + Vector((x, 0, -.5)) - d * 1.6, B + Vector((x, 0, -.5)) + d * .8, .5, .42, 6)
    for i in range(9):
        if i in (3, 7):
            continue
        p = A.lerp(B, (i + .5) / 9)
        old_plank((p.x + rr.uniform(-.3, .3), p.y, p.z + .12), rr.uniform(6.4, 7.6), (slope, 0, rr.uniform(-.07, .07)), ('deski_m', 'deski2', 'deski_p')[i % 3])
    limb('lupek', (9.6, -13.4, -52), (9.4, -12.4, -40.0), 2.7, 2.0, 6)
    # loose planks in the gravel
    for k, (x, y, rz) in enumerate(((-3.5, -9.0, .5), (-20, -9.6, 1.2), (12.0, -6.5, 2.2), (-28, -12.6, .3), (4.5, 8.0, 2.6))):
        old_plank((x, y, ground(x, y) + .15), 6.0, (.05, .06, rz), ('deski_p', 'deski2', 'deski_m')[k % 3])
    # the stream's boulders
    for k, (x, d, s) in enumerate(((-47, -9.5, 2.6), (-38, -10.5, 2.0), (-25, -11, 2.4), (-17, -9.5, 1.6), (34, -11, 2.6), (41, -9.6, 1.9), (47, -11, 2.8), (38, 9.0, 1.8), (48, 9.4, 2.2), (-31, 7.4, 1.5), (34, 6, 1.4))):
        y = .14 * x + d
        rock('lupek2' if d < 0 else 'bazalt3', (x, y, ground(x, y) + .5), (s, s * .85, s * .75), 880 + k, 10)


def paving():
    """The old road's slabs over both terraces: slate and moss before the bridge, black and ash past it."""
    global G
    G = 'droga'
    rr = random.Random(44)
    for s in (-1, 1):
        for i in range(8):
            y = s * (45.6 + i * 3.45)
            n = 4 if i % 2 else 3
            keep = 1 - .05 * i
            x0 = -6.7 + rr.uniform(-.3, .3)
            for j in range(n):
                w = 13.4 / n
                if rr.random() > keep:
                    continue
                cx, cy = x0 + w * (j + .5), y + rr.uniform(-.15, .15)
                q = [(cx + a * (w / 2 - .08) + rr.uniform(-.22, .1) * a, cy + b * 1.55 + rr.uniform(-.2, .05) * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if rr.random() < .3:       # a corner gone
                    c = q[2]
                    q[2:3] = [(c[0], c[1] - 1.1), (c[0] - 1.1, c[1])]
                tilt = rr.uniform(-.05, .05)
                top = [(a, b, ground(a, b) + .2 + tilt * (a - cx)) for a, b in q]
                bot = [(a, b, ground(a, b) - .4) for a, b in q]
                m = ('lupek', 'lupek2', 'lupek')[rr.randrange(3)] if s < 0 else ('bazalt2', 'bazalt', 'bazalt2')[rr.randrange(3)]
                poly(m, top)
                for k in range(len(q)):
                    e = (k + 1) % len(q)
                    poly(m, [bot[k], bot[e], top[e], top[k]])
    # what lies about the terraces' edges, low: ash in drifts and moss between
    for k, (x, y, a, b) in enumerate(((-9.5, -52, 2.6, 1.6), (9.8, -58, 2.2, 3.0), (-10.5, -68, 3.0, 2.0), (9.6, -73, 2.4, 1.8), (9.8, 51, 2.4, 3.0), (-10.0, 60, 3.0, 2.2), (10.4, 66, 2.6, 2.6), (-9.6, 73, 2.0, 2.8))):
        blob(('mech', 'mech2')[k % 2] if y < 0 else 'popiol', (x, y, min(ground(x + e * a * .7, y + f * b * .7) for e in (-1, 0, 1) for f in (-1, 0, 1)) - .04), (a, b, .24), 960 + k, 9)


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
FIGS = [(.8, -60.0, .15, 0.0), (19.5, 1.0, PLAT, 1.0), (-1.5, 62.0, .15, 3.1), (-1.0, -17.0, deck_z(-17), 0.3), (-20.0, -5.4, -48.6, 1.2)]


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


def cull():
    """Without the faces nobody can see: wholly inside other closed pieces, or wholly under the game's ground."""
    from mathutils.bvhtree import BVHTree
    shells = []
    for g, items in BM.items():
        for m, b in items.items():
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4) if False else None
            seen = set()
            b.faces.index_update()
            for f0 in b.faces:
                if f0.index in seen:
                    continue
                st, fs = [f0], []
                seen.add(f0.index)
                while st:
                    f = st.pop()
                    fs.append(f)
                    for e in f.edges:
                        for h in e.link_faces:
                            if h.index not in seen:
                                seen.add(h.index)
                                st.append(h)
                vs = {v for f in fs for v in f.verts}
                closed = all(len(e.link_faces) == 2 for f in fs for e in f.edges)
                lo = [min(v.co[i] for v in vs) for i in range(3)]
                hi = [max(v.co[i] for v in vs) for i in range(3)]
                shells.append([b, fs, closed, lo, hi, None])
    solid = [s for s in shells if s[2]]

    def tree(s):
        if s[5] is None:
            pts, pl = [], []
            for f in s[1]:
                pl.append(list(range(len(pts), len(pts) + len(f.verts))))
                pts += [v.co.copy() for v in f.verts]
            s[5] = BVHTree.FromPolygons(pts, pl)
        return s[5]

    def within(s, p):
        n, q, d = 0, p.copy(), Vector((.0137, .0211, 1)).normalized()
        while n < 60:
            h = tree(s)
            h = h.ray_cast(q, d)[0]
            if h is None:
                return n % 2 == 1
            n += 1
            q = h + d * 1e-3
        return False
    dead = []
    for s in shells:
        near = [t for t in solid if t is not s and all(t[3][i] < s[4][i] and t[4][i] > s[3][i] for i in range(3))]
        for f in s[1]:
            c = f.calc_center_median()
            if all(v.co.z < ground(v.co.x, v.co.y) - 1.2 for v in f.verts) and abs(c.x) < 53 and c.z < ground(c.x, c.y) - 1.2:
                dead.append((s[0], f))
                continue
            pts = [c] + [v.co.lerp(c, .02) for v in f.verts] + [(a.co + b_.co) / 2 for a, b_ in zip(f.verts, list(f.verts)[1:] + [f.verts[0]])]
            cand = [t for t in near if all(t[3][i] < c[i] < t[4][i] for i in range(3))]
            if any(all(within(t, p) for p in pts) for t in cand):
                dead.append((s[0], f))
    by = {}
    for b, f in dead:
        by.setdefault(id(b), (b, []))[1].append(f)
    n = sum(len(f.verts) - 2 for _, f in dead)
    for b, fs in by.values():
        bmesh.ops.delete(b, geom=fs, context='FACES')
    print('CULLED', n, 'triangles nobody sees')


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
        ((1.5, -83.0, 8.5), (0.0, -10.0, 13.0), 19, 'PERSP'),        # (1) the road out of Duskwood: the wardens, the span
        ((-96.0, -40.0, 74.0), (0.0, 2.0, 0.0), 22, 'PERSP'),      # (2) 3/4 from above, the canyon's walls cut down
        ((11.0, 5.4, 5.2), (30.0, .6, -1.8), 16, 'PERSP'),       # (3) from the deck on to the fortified landing
        ((-1.5, 80.0, 9.0), (1.0, 34.0, 11.0), 18, 'PERSP'),       # (4) the Ashen terrace (the Elite's place), its wardens
        ((-10.2, -7.9, 1.0), (-24.0, 6.0, -46.0), 17, 'PERSP'),    # (5) over the rail down to the floor
        ((-42.0, -9.0, -39.0), (0.0, 7.0, -36.0), 19, 'PERSP'),    # (6) the floor: the wyrm, the lava, the first bridge
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),        # (7) top-down
    ]
    FULL = (1, 3, 4)
    only = [int(c, 36) for c in arg('--shots', '12346')]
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
    chasm_floor()
    paving()
    cull()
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
