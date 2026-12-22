"""Stare Wyrobisko v01/v02 (swiat.stare-wyrobisko): the Old Quarry Dig of Szepczące Łąki (lvl 1-20, hunting ground of
kobold miners and goblin scouts, area meadows_diggings, lvl 11-15).

An abandoned open-cut stone quarry bitten into a green hillside. A horseshoe of pale stone walls opens to the south
(the approach road): three terraces cut in steps of 5.5 studs (the same steps as the terrain pit of the Old Quarry:
-12.5 / -7 / -1.5 / ground), each face made of cut blocks in two bedding layers, the ledges walkable and sloping down
to the floor at both ends of the horseshoe, the grassy rim on top. Against the north-west face a timber scaffold with
two decks and ladders (the upper deck level with the first terrace), a second scaffold on the first terrace up to the
second, a timber ramp along the north-east face from the floor to the first terrace, ladders to the top terrace. In
the north face the boarded mine adit (timber portal, planks nailed across, a gap at the bottom), a minecart track out
of it with an upright cart in the mouth and an overturned cart with spilled ore at its end. Heaps of cut blocks, a
broken stone-cutting saw table with a half-cut block and a snapped frame saw, tool racks with picks, sledges and
shovels, a worker's hut by the mouth, lanterns on posts, and grass, wildflowers, bushes and young trees reclaiming
the ledges and the edges. The middle of the floor is a wide open plaza for monsters.

Units: 1 Blender unit = 1 stud. Origin = the quarry floor at the middle of the mouth line (the horseshoe's centre is
(0, 8)). The approach road comes from -Y (game +Z). Blender Z up, the GLB is Y up. One object per element group
(wyrob_<group>), each with its own material slots, object origin = bottom centre; the 1-stud marker cube
`world_old_quarry_01__ref` sits at the scene origin. No gallows-like frames: no winch, crane or hanging hooks.

v02 (owner on v01: "could be a bit taller, more cliffs"): four sheer cut-stone faces of 8 studs (8/16/24/32) with
6-stud ledges, above them a rugged natural rock cliff to ~44 (strata, undercuts, small overhang lips, ragged top),
four rock shelves overhanging the top ledge, a rock spur jutting onto the floor in the west, tors on the rim, a spring
falling off one shelf into a pool on the top ledge and trickling down the faces to a puddle on the floor, a third
scaffold and more ladders. Everything else as v01. `--ver v01` still builds v01 exactly (same geometry, same seeds).

    /tmp/bpyenv/bin/python build.py --ver v01|v02 [--no-render] [--samples 24] [--shots 1234] [--dbg x,y,z,tx,ty,tz,lens]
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
REF = 'world_old_quarry_01'
PREFIX = 'wyrob_'

PAL = {
    # pale quarry stone (limestone), bedding layers, gravel floor, dust
    'kamien': '#CFC8B8', 'kamien2': '#BDB5A4', 'kamien3': '#DDD7CA', 'kamien_c': '#A39B8B', 'kamien_d': '#8C8576',
    'zwir': '#B3AC9C', 'zwir2': '#9E9788', 'ziemia': '#8C7A5E', 'ziemia2': '#806E54',
    # green reclaiming it
    'trawa': '#6E9A48', 'trawa2': '#5D8C3E', 'trawa3': '#7DA64B', 'mech': '#55803E', 'lisc': '#4F7A3A',
    'lisc2': '#5D8C3E', 'lisc3': '#6E9A48', 'brzoza': '#D8D4CA', 'kora': '#4A3A2E',
    'kwiat_z': '#EAC94A', 'kwiat_b': '#F2EFE6', 'kwiat_f': '#9A78C0', 'kwiat_o': '#E08A3C', 'kwiat_n': '#6F8FD0',
    # timber, planks, roof
    'drewno': '#6E4A2E', 'deski': '#8A6240', 'belki': '#3B2A1F', 'stare': '#7E6A55', 'stare2': '#6A5B4B',
    'drzwi': '#2E2017', 'dach': '#4B3A35', 'dach2': '#3A2D29', 'lina': '#A8926A',
    # iron, ore, darkness, light
    'metal': '#2A2A2E', 'rdza': '#6E4A36', 'ruda': '#8A6A4A', 'ruda2': '#4A8A6A', 'czern': '#0E0C0A',
    'ogien': '#FFB35C', 'okno': '#F4B862', 'beczka': '#6E5A44', 'obrecz': '#3A3634',
    # v02: natural weathered rock above the cut faces, spring water
    'skala': '#A39D90', 'skala2': '#8E887C', 'skala3': '#B5AE9F',
    'woda': '#8EC3DA', 'woda2': '#DCEFF6', 'woda3': '#5E92AE',
}
EMIT = {'ogien': 4.0, 'okno': 1.6}
ROUGH = {'metal': 0.5, 'rdza': 0.7, 'woda': 0.15, 'woda2': 0.3, 'woda3': 0.08}
METAL = {'metal': 0.5}
CTX = {'c_grass': '#5F8A40', 'c_grass2': '#6A9446', 'c_hill': '#557E3C', 'c_road': '#7A6650', 'c_tree': '#2E5A34',
       'c_tree2': '#3A6A3A', 'c_far': '#4A5A78', 'c_far2': '#3E4C68', 'c_snow': '#DCE5F0', 'c_man': '#3C4560',
       'c_trunk': '#3A2C22'}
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



# ---------------------------------------------------------------- quarry layout
CX, CY = 0.0, 8.0                        # centre of the horseshoe
V2 = VER != 'v01'
if not V2:
    RXS = [38.0, 46.0, 54.0, 62.0]       # faces of tier 0, 1, 2 and the start of the rim (x radius)
    RYS = [32.0, 40.0, 48.0, 56.0]       # (y radius)
    HS = [7.0, 14.0, 21.0]               # tops of the three terraces
    RIM_IN, RIM_OUT = 21.8, 26.0         # rim top at its inner / outer edge (the hill goes on rising)
    A0, A1 = -25.0, 205.0                # the horseshoe's arc (degrees), open to the south
    TAPER = 42.0
else:
    # v02: taller and cliffier. Four sheer cut-stone faces of 8 studs (8 / 16 / 24 / 32), 6-stud ledges, and above
    # them a rugged natural rock cliff (face 4) of ~12 studs up to the rim at ~44, the hill rising on to ~49.
    RXS = [35.0, 41.0, 47.0, 53.0, 58.0, 60.5]
    RYS = [29.0, 35.0, 41.0, 47.0, 52.0, 54.5]
    HS = [8.0, 16.0, 24.0, 32.0, 44.0]
    RIM_IN, RIM_OUT = 44.6, 49.0
    A0, A1 = -28.0, 208.0
    TAPER = 54.0
ROX, ROY = 69.0, 63.0                    # outer edge of the grassy rim
NT = len(HS)                             # number of faces (v02: the last one is natural rock)
ROCKK = NT - 1 if V2 else None


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def fall(a):
    """Height factor along the arc: 1 in the middle, sloping down to 0.1 at both ends of the horseshoe."""
    if a < A0 or a > A1:
        return 0.0
    d = min(a - A0, A1 - a)
    return 0.1 + 0.9 * smooth(d / TAPER)


def ep(rx, ry, a, cx=CX, cy=CY):
    r = math.radians(a)
    return (cx + rx * math.cos(r), cy + ry * math.sin(r))


def frame_at(rx, ry, a):
    """Point on an ellipse and the yaw that turns local +Y outward (into the wall), local +X along the arc."""
    r = math.radians(a)
    x, y = CX + rx * math.cos(r), CY + ry * math.sin(r)
    nx, ny = math.cos(r) / rx, math.sin(r) / ry
    L = math.hypot(nx, ny)
    nx, ny = nx / L, ny / L
    return x, y, math.atan2(-nx, ny)


def ang(x, y, k=0):
    a = math.degrees(math.atan2((y - CY) / RYS[k], (x - CX) / RXS[k]))
    if a < -90:
        a += 360
    return a


def ground_z(x, y):
    """Top of the model under (x, y): floor, terrace ledge or rim."""
    for k in range(NT):
        if ((x - CX) / RXS[k]) ** 2 + ((y - CY) / RYS[k]) ** 2 < 1:
            if k == 0:
                return 0.0
            return HS[k - 1] * fall(ang(x, y, k))
    if ((x - CX) / RXS[NT]) ** 2 + ((y - CY) / RYS[NT]) ** 2 < 1:
        return HS[NT - 1] * fall(ang(x, y, NT - 1))
    e = math.sqrt(((x - CX) / ROX) ** 2 + ((y - CY) / ROY) ** 2)
    if e < 1.0:
        a = ang(x, y, NT)
        t = (math.sqrt(((x - CX) / RXS[NT]) ** 2 + ((y - CY) / RYS[NT]) ** 2) - 1) / (ROX / RXS[NT] - 1)
        return (RIM_IN + (RIM_OUT - RIM_IN) * max(0, min(1, t))) * fall(a)
    return 0.0


def zone(x, y):
    """0 floor, 1..NT on a ledge (tier top), NT+1 rim, -1 outside."""
    for k in range(NT + 1):
        if ((x - CX) / RXS[k]) ** 2 + ((y - CY) / RYS[k]) ** 2 < 1:
            if k > 0 and fall(ang(x, y, min(k, NT - 1))) == 0:
                return 0
            return k
    if ((x - CX) / ROX) ** 2 + ((y - CY) / ROY) ** 2 < 1:
        return NT + 1 if fall(ang(x, y, NT)) > 0 else 0
    return -1


def face_dist(x, y, k):
    """Approx. distance (studs) of (x, y) inside face k (positive = in front of the face)."""
    e = math.sqrt(((x - CX) / RXS[k]) ** 2 + ((y - CY) / RYS[k]) ** 2)
    return (1 - e) * (RXS[k] + RYS[k]) / 2


# ---------------------------------------------------------------- walls
STONES = ['kamien', 'kamien2', 'kamien3', 'kamien']


def seg_hull(m, rin0, rin1, rout_x, rout_y, a0, a1, z0, zt0, zt1, k):
    """Polar block between angles a0..a1 from the face (radius scale rin) back to the outer ellipse."""
    pts = []
    for a, rin, zt in ((a0, rin0, zt0), (a1, rin1, zt1)):
        for (rx, ry) in ((RXS[k] + rin, RYS[k] + rin), (rout_x, rout_y)):
            x, y = ep(rx, ry, a)
            pts.append((x, y, z0))
            pts.append((x, y, zt))
    hull(m, pts)


def walls():
    global G
    rr = random.Random(11)
    for k in range(NT):
        if k == ROCKK:
            rock_cliff(k, rr)
            continue
        if V2:
            G = 'sciany' if k < 2 else 'sciany2'
        else:
            G = 'sciany' if k < 2 else 'skarpa'
        rmid = (RXS[k] + RYS[k]) / 2
        n = max(8, int(math.radians(A1 - A0) * rmid / 5.2))
        outx, outy = RXS[k + 1] + 1.2, RYS[k + 1] + 1.2
        for i in range(n):
            a0 = A0 + (A1 - A0) * i / n
            a1 = A0 + (A1 - A0) * (i + 1) / n
            f0, f1 = fall(a0), fall(a1)
            top0 = HS[k] * f0 + rr.uniform(-0.15, 0.15)
            top1 = HS[k] * f1 + rr.uniform(-0.15, 0.15)
            jin = rr.uniform(-0.45, 0.35)
            # two bedding layers: lower full-depth block, upper set back a little, own tones
            split = rr.uniform(0.42, 0.6)
            m1 = 'kamien_c' if rr.random() < 0.3 else rr.choice(STONES)
            m2 = rr.choice(STONES)
            if V2 and top0 > 4.0 and top1 > 4.0:
                # v02: three bedding layers of a sheer 8-stud face, each a little set back or proud
                s1 = rr.uniform(0.3, 0.4)
                s2 = rr.uniform(0.62, 0.72)
                m3 = rr.choice(STONES)
                seg_hull(m1, jin, jin, outx, outy, a0, a1, -1.0, top0 * s1, top1 * s1, k)
                j2 = jin + rr.uniform(-0.25, 0.45)
                seg_hull(m2, j2, j2, outx, outy, a0, a1, min(top0, top1) * s1 - 0.01, top0 * s2, top1 * s2, k)
                j3 = jin + rr.uniform(0.0, 0.6)
                seg_hull(m3, j3, j3, outx, outy, a0, a1, min(top0, top1) * s2 - 0.01, top0, top1, k)
            elif top0 > 1.4 and top1 > 1.4:
                seg_hull(m1, jin, jin, outx, outy, a0, a1, -1.0, top0 * split, top1 * split, k)
                back = rr.uniform(0.25, 0.7)
                seg_hull(m2, jin + back, jin + back, outx, outy, a0, a1, top0 * split - 0.01, top0, top1, k)
            else:
                seg_hull(m1, jin, jin, outx, outy, a0, a1, -1.0, max(top0, 0.3), max(top1, 0.3), k)
            # a few half-cut blocks standing proud of the face
            if rr.random() < 0.16 and top0 > 3:
                am = (a0 + a1) / 2 + rr.uniform(-1.5, 1.5)
                x, y, rz = frame_at(RXS[k], RYS[k], am)
                with place((x, y, 0), rz=rz):
                    hz = HS[k - 1] * fall(am) if k else 0.0
                    h = rr.uniform(1.6, 2.6)
                    boxr(rr.choice(STONES), -1.4, 1.4, -1.5, 0.5, hz - 0.2, hz + h)
            # (grass ribbons are laid per tier below)
        # grass reclaiming the ledge: a ribbon along the back (foot of the next face), varying width, a few gaps
        widths = [rr.uniform(1.8, 6.6) if rr.random() < 0.88 else 0.0 for i in range(n + 1)]
        for i in range(n):
            if widths[i] == 0.0 and widths[i + 1] == 0.0:
                continue
            a0 = A0 + (A1 - A0) * i / n
            a1 = A0 + (A1 - A0) * (i + 1) / n
            pts = []
            for a, w in ((a0, widths[i]), (a1, widths[i + 1])):
                zt = HS[k] * fall(a)
                w = max(w, 0.4)
                if V2:
                    w = min(w * 0.8, RXS[k + 1] - RXS[k] - 1.2)
                for (rx, ry) in ((RXS[k + 1] - w, RYS[k + 1] - w), (RXS[k + 1] + 0.3, RYS[k + 1] + 0.3)):
                    x, y = ep(rx, ry, a)
                    pts.append((x, y, zt + 0.18))
                    pts.append((x, y, zt - 0.3))
            hull('trawa' if i % 4 else 'trawa3', pts)
    # the grassy rim
    G = 'skarpa'
    n = int(math.radians(A1 - A0) * RXS[NT] / 5.0)
    for i in range(n):
        a0 = A0 + (A1 - A0) * i / n
        a1 = A0 + (A1 - A0) * (i + 1) / n
        pts = []
        for a in (a0, a1):
            f = fall(a)
            for (rx, ry, zt) in ((RXS[NT] - 0.6, RYS[NT] - 0.6, RIM_IN * f), (ROX, ROY, RIM_OUT * f)):
                x, y = ep(rx, ry, a)
                pts += [(x, y, -1.0), (x, y, zt + rr.uniform(-0.1, 0.1))]
        hull('trawa' if i % 3 else 'trawa2', pts)
        # an earth lip where the turf meets the top face
        if rr.random() < 0.5:
            am = (a0 + a1) / 2
            f = fall(am)
            pts = []
            for a in (a0 + 0.5, a1 - 0.5):
                for d in (-0.7, 0.4):
                    x, y = ep(RXS[NT] + d, RYS[NT] + d, a)
                    pts += [(x, y, HS[NT - 1] * fall(a) - 0.3), (x, y, RIM_IN * fall(a) + 0.05)]
            hull('ziemia' if not V2 else rr.choice(['skala2', 'ziemia']), pts)
    if V2:
        rim_tors()



# ---------------------------------------------------------------- v02: natural rock cliff, overhangs, spur, water
ROCKS = ['skala', 'skala2', 'skala3', 'skala']


def rock_cliff(k, rr):
    """Rugged natural rock above the cut faces: per segment three strata, the lowest often undercut, the top one
    often jutting out as a small overhang; faces lean, tops are ragged."""
    global G
    G = 'urwisko'
    rmid = (RXS[k] + RYS[k]) / 2
    n = int(math.radians(A1 - A0) * rmid / 4.6)
    outx, outy = RXS[k + 1] + 1.2, RYS[k + 1] + 1.2
    # uneven segment widths (columns and cracks of different size)
    wts = [rr.uniform(0.45, 1.6) for i in range(n)]
    cum = [0.0]
    for w_ in wts:
        cum.append(cum[-1] + w_)
    angs = [A0 + (A1 - A0) * c / cum[-1] for c in cum]
    for i in range(n):
        a0, a1 = angs[i], angs[i + 1]
        ends = []
        peak = rr.uniform(2.0, 4.5) if rr.random() < 0.18 else 0.0
        for a in (a0, a1):
            f = fall(a)
            b = HS[k - 1] * f
            t = b + (HS[k] - HS[k - 1]) * f + (rr.uniform(-1.4, 1.8) + peak * rr.uniform(0.6, 1.0)) * f
            ends.append((a, b, t))
        tall = min(e[2] - e[1] for e in ends)
        if tall < 2.5:
            pts = []
            for a, b, t in ends:
                o = rr.uniform(-0.6, 0.6)
                for (rx, ry) in ((RXS[k] + o, RYS[k] + o), (outx, outy)):
                    x, y = ep(rx, ry, a)
                    pts += [(x, y, b - 1.0), (x, y, max(t, b + 0.4))]
            hull(rr.choice(ROCKS), pts)
            continue
        cuts = [0.0, rr.uniform(0.25, 0.4), rr.uniform(0.58, 0.74), 1.0]
        offs = [(rr.uniform(-0.2, 1.1), rr.uniform(-0.6, 0.7)),          # band 0: (low edge, high edge) offset
                (rr.uniform(-0.9, 0.6), rr.uniform(-1.1, 0.5)),
                (rr.uniform(-0.8, 0.4), rr.uniform(-2.2, 0.2))]          # top band may jut out (overhang lip)
        for bi in range(3):
            lo_o, hi_o = offs[bi]
            pts = []
            for j, (a, b, t) in enumerate(ends):
                lo = b + (t - b) * cuts[bi] - (1.0 if bi == 0 else 0.02)
                hi = b + (t - b) * cuts[bi + 1]
                tw = rr.uniform(-0.35, 0.35)
                for (o, z) in ((lo_o + tw, lo), (hi_o + tw, hi)):
                    x, y = ep(RXS[k] + o, RYS[k] + o, a)
                    pts.append((x, y, z))
                x, y = ep(outx, outy, a)
                pts += [(x, y, lo), (x, y, hi)]
            # now and then a knob breaks the flat face (at a random height and place)
            if rr.random() < 0.35:
                am = a0 + (a1 - a0) * rr.uniform(0.25, 0.75)
                fm = fall(am)
                o = min(lo_o, hi_o) - rr.uniform(0.3, 1.0)
                x, y = ep(RXS[k] + o, RYS[k] + o, am)
                bm = HS[k - 1] * fm
                tm = (ends[0][2] + ends[1][2]) / 2
                pts.append((x, y, bm + (tm - bm) * (cuts[bi] + (cuts[bi + 1] - cuts[bi]) * rr.uniform(0.2, 0.8))))
            hull(rr.choice(ROCKS) if bi else rr.choice(['skala2', 'skala']), pts)


def overhang(a, jut, zb, w, seed, grass=True):
    """A rock shelf jutting out of the rock cliff at angle a: thick where it leaves the wall, thinning to a ragged lip
    jut studs out, its underside zb above the ledge below (walkable under it)."""
    global G
    G = 'urwisko'
    rr = random.Random(seed)
    x, y, rz = frame_at(RXS[ROCKK], RYS[ROCKK], a)
    f = fall(a)
    h = (HS[ROCKK] - HS[ROCKK - 1] - zb) * f + 0.4     # the shelf's top is the cliff's top
    zb = HS[ROCKK - 1] * f + zb
    top = zb + h
    with place((x, y, 0), rz=rz):
        # local: -Y into the pit, +Y into the wall, X along the arc
        # the shelf: underside rises to the lip, top slopes gently down to it
        hull('skala2', [(-w / 2, 3.0, zb - 2.5), (w / 2, 3.0, zb - 3.0), (-w / 2, 3.0, top), (w / 2, 3.0, top + 0.3),
                        (-w * 0.45, -jut * 0.5, zb - 0.4), (w * 0.42, -jut * 0.5, zb - 0.6),
                        (-w * 0.34, -jut, zb + h * 0.35), (w * 0.3, -jut * 0.95, zb + h * 0.25),
                        (-w * 0.36, -jut * 0.92, top - h * 0.15), (w * 0.3, -jut * 0.9, top - h * 0.2),
                        (-w * 0.05, -jut * 1.05, zb + h * 0.55)])
        # a lighter cap stratum, set back, and a ragged chunk at the lip
        hull('skala3', [(-w * 0.48, 3.0, top - 0.5), (w * 0.5, 3.0, top - 0.3), (-w * 0.45, 3.0, top + 1.1),
                        (w * 0.47, 3.0, top + 1.3), (-w * 0.38, -jut * 0.7, top - 0.4), (w * 0.33, -jut * 0.72, top - 0.5),
                        (-w * 0.3, -jut * 0.62, top + 0.5), (w * 0.28, -jut * 0.6, top + 0.6)])
        rock('skala', (w * 0.18, -jut * 0.82, zb + h * 0.4), (w * 0.22, jut * 0.2, h * 0.55), seed + 3, 9)
        if grass:
            hull('trawa2', [(-w * 0.42, 3.1, top + 1.15), (w * 0.44, 3.1, top + 1.35), (-w * 0.3, -jut * 0.55, top + 0.6),
                            (w * 0.26, -jut * 0.52, top + 0.65), (-w * 0.42, 3.1, top + 1.45), (w * 0.44, 3.1, top + 1.65),
                            (-w * 0.3, -jut * 0.55, top + 0.9), (w * 0.26, -jut * 0.52, top + 0.95)])
            G = 'zielen'
            for j in range(3):
                x0 = -w * 0.3 + j * w * 0.25
                hull(rr.choice(['mech', 'lisc']),
                     [(x0 - 0.9, -jut * 0.68, top + 0.3), (x0 + 0.8, -jut * 0.66, top + 0.3),
                      (x0 - 0.2, -jut * 0.74, top - rr.uniform(1.5, 3.0)), (x0, -jut * 0.45, top + 0.5)])
            G = 'urwisko'
    return x, y, rz


def spur(a, seed):
    """A jagged natural rock prow jutting out of the lowest faces onto the floor: leaning rock columns of different
    heights, the tallest against the wall, leaning back on it."""
    global G
    G = 'urwisko'
    rr = random.Random(seed)
    x, y, rz = frame_at(RXS[0], RYS[0], a)
    with place((x, y, 0), rz=rz):
        # (x0, y0) footprint centre, half sizes, height, lean back, material
        cols = ((0.0, -1.0, 4.2, 4.0, 18.5, 1.2, 'skala2'), (-2.8, -5.0, 3.0, 3.0, 12.0, 0.9, 'skala'),
                (2.6, -5.6, 2.8, 2.6, 9.5, 0.8, 'skala3'), (-0.4, -8.6, 2.6, 2.0, 5.0, 0.5, 'skala2'),
                (3.6, 0.2, 2.4, 2.6, 14.0, 1.0, 'skala'))
        for (cx, cy, hx, hy, hh, lean, m) in cols:
            tz = [hh + rr.uniform(-1.2, 1.2) for _ in range(4)]
            pts = []
            for j, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
                pts.append((cx + sx * hx * rr.uniform(0.85, 1.1), cy + sy * hy * rr.uniform(0.85, 1.1), -0.8))
                pts.append((cx + sx * hx * 0.7, cy + sy * hy * 0.7 + lean, tz[j] - (1.5 if sy < 0 else 0.0)))
            hull(m, pts)
        rock('skala2', (4.5, -10.5, 0.6), (1.8, 1.4, 1.2), seed + 1, 9, flat=0.4)
        for j in range(5):
            rock('kamien_c', (rr.uniform(-5, 5), rr.uniform(-12, -9), 0.15), (0.6, 0.5, 0.4), seed + 10 + j, 6, flat=0.3)
        G = 'zielen'
        hull('mech', [(-3.6, -6.4, 11.0), (-1.6, -6.4, 11.2), (-3.2, -6.7, 7.0), (-2.0, -6.9, 8.0), (-2.6, -5.2, 11.4)])
        hull('trawa2', [(-2.4, -1.0, 18.0), (2.4, -1.0, 18.0), (-2.0, 2.4, 18.4), (2.0, 2.4, 18.4),
                        (-2.4, -1.0, 18.3), (2.4, -1.0, 18.3), (-2.0, 2.4, 18.7), (2.0, 2.4, 18.7)])
        G = 'urwisko'


def rim_tors():
    """Weathered rock outcrops on the rim and along the top of the rock cliff."""
    global G
    G = 'urwisko'
    rr = random.Random(17)
    for i, (a, d, s) in enumerate(((-8, 3.0, 2.2), (22, 5.0, 3.2), (48, 2.0, 2.6), (96, 4.5, 3.6), (118, 1.8, 2.4),
                                   (146, 5.5, 3.0), (172, 2.5, 2.8), (196, 4.0, 2.2), (70, 7.0, 2.0))):
        x, y = ep(RXS[NT] + d, RYS[NT] + d, a)
        z = ground_z(x, y)
        rock(rr.choice(ROCKS), (x, y, z + s * 0.35), (s * 1.5, s * 1.1, s * 1.1), 1700 + i, 11, flat=0.3)
        rock(rr.choice(ROCKS), (x + rr.uniform(-2, 2), y + rr.uniform(-2, 2), z + s * 0.6), (s * 0.7, s * 0.6, s * 1.2),
             1750 + i, 9, flat=0.3)


AW = 57.0     # angle of the waterfall


def waterfall():
    """A thin spring spills off a rock tongue onto the top ledge into a pool, then trickles down the cut faces in a
    stream of small falls to a puddle on the floor."""
    global G
    k = ROCKK
    overhang(AW, 4.4, 6.8, 6.5, 1801, grass=True)
    G = 'woda'
    x, y, rz = frame_at(RXS[k], RYS[k], AW)
    base = HS[k - 1] * fall(AW)
    tip = base + 6.8 + 1.2
    with place((x, y, 0), rz=rz):
        # the falling sheet: from a crack at the tongue's tip to the pool, two strands
        hull('woda', [(-0.9, -3.4, tip), (0.8, -3.4, tip), (-0.9, -3.7, tip), (0.8, -3.7, tip),
                      (-1.2, -3.4, base + 0.2), (1.1, -3.4, base + 0.2), (-1.2, -3.8, base + 0.2), (1.1, -3.8, base + 0.2)])
        hull('woda2', [(0.25, -3.6, tip - 0.4), (0.5, -3.6, tip - 0.4), (0.3, -3.85, base + 0.3), (0.6, -3.85, base + 0.3),
                       (0.25, -3.7, tip - 0.4), (0.5, -3.7, tip - 0.4)])
        # the pool on the top ledge, a stone ring and foam
        cyl('woda3', (0, -3.0, base + 0.02), 2.0, 0.25, 9)
        blob('woda2', (0.0, -3.5, base + 0.3), (0.9, 0.7, 0.3), 1810, 8)
        for j in range(7):
            an = math.pi * (0.1 + 0.8 * j / 6) + (math.pi if j % 2 else 0) * 0
            rock(rr_pick(j), (2.3 * math.cos(an + math.pi), -3.0 + 2.0 * math.sin(an + math.pi), base + 0.25),
                 (0.6, 0.5, 0.45), 1820 + j, 6, flat=0.3)
    # the stream down the cut faces: a strip on each face, a runnel across each ledge
    for j in range(k - 1, -1, -1):
        zt = HS[j] * fall(AW)
        zb = HS[j - 1] * fall(AW) if j else 0.0
        fx, fy, frz = frame_at(RXS[j], RYS[j], AW)
        with place((fx, fy, 0), rz=frz):
            hull('woda', [(-0.6, -1.05, zt + 0.25), (0.6, -1.05, zt + 0.25), (-0.6, -0.75, zt + 0.25), (0.6, -0.75, zt + 0.25),
                          (-0.85, -1.25, zb + 0.1), (0.8, -1.25, zb + 0.1), (-0.85, -0.95, zb + 0.1), (0.8, -0.95, zb + 0.1)])
            hull('woda2', [(0.1, -1.15, zt + 0.2), (0.35, -1.15, zt + 0.2), (0.15, -1.35, zb + 0.15), (0.45, -1.35, zb + 0.15),
                           (0.1, -1.25, zt + 0.2), (0.35, -1.25, zt + 0.2)])
            blob('woda2', (0.0, -1.6, zb + 0.15), (0.8, 0.6, 0.22), 1830 + j, 8)
        # the runnel across the ledge below this face's top (from the face above to this face's edge)
        if j < k:
            p0 = Vector(ep(RXS[j + 1] - 3.0, RYS[j + 1] - 3.0, AW))
            p1 = Vector(ep(RXS[j] - 0.6, RYS[j] - 0.6, AW + 0.6))
            if j + 1 == k:
                p0 = Vector(ep(RXS[k] - 3.0, RYS[k] - 3.0, AW))
            else:
                p0 = Vector(ep(RXS[j + 1] - 1.0, RYS[j + 1] - 1.0, AW))
            beam('woda3', (p0.x, p0.y, zt + 0.24), (p1.x, p1.y, zt + 0.24), 0.12, 1.6)
    # the puddle on the floor
    px, py = ep(RXS[0] - 3.4, RYS[0] - 3.4, AW)
    hull('woda3', [(px + 3.6 * math.cos(t) * (1 + 0.15 * math.sin(3 * t)), py + 2.6 * math.sin(t), zz)
                   for t in [i * 2 * math.pi / 10 for i in range(10)] for zz in (0.02, 0.14)])
    rr = random.Random(1840)
    for j in range(6):
        t = rr.uniform(0, 2 * math.pi)
        rock('kamien_c', (px + 3.9 * math.cos(t), py + 2.9 * math.sin(t), 0.15), (0.5, 0.4, 0.3), 1841 + j, 6, flat=0.3)


def rr_pick(j):
    return ['skala', 'kamien_c', 'skala2'][j % 3]


def moss():
    """Moss and creeper tongues draped over the top edges of the faces."""
    global G
    G = 'zielen'
    rr = random.Random(12)
    for i in range(34 if not V2 else 56):
        k = rr.randrange(NT)
        a = rr.uniform(A0 + 25, A1 - 25)
        f = fall(a)
        top = HS[k] * f
        if top < 3:
            continue
        x, y, rz = frame_at(RXS[k], RYS[k], a)
        w = rr.uniform(1.6, 4.0)
        d = rr.uniform(1.6, min(4.5, top - 0.8))
        with place((x, y, 0), rz=rz):
            hull(rr.choice(['mech', 'lisc', 'trawa2']),
                 [(-w / 2, -0.75, top + 0.15), (w / 2, -0.75, top + 0.15), (-w / 2, 0.8, top + 0.2), (w / 2, 0.8, top + 0.2),
                  (-w * 0.3, -0.7, top - d), (w * 0.25, -0.7, top - d * 0.8), (0, -0.95, top - d * 0.5),
                  (-w * 0.45, -0.55, top - d * 0.4)])


# ---------------------------------------------------------------- floor, road, rubble
def floor():
    global G
    G = 'dno'
    rr = random.Random(13)
    n = 44
    # outer meadow turf under everything (blends into the terrain)
    pts = [(CX + (ROX + 1) * math.cos(2 * math.pi * i / n), CY + (ROY + 1) * math.sin(2 * math.pi * i / n), 0.0)
           for i in range(n)]
    poly('trawa2', pts)
    # pale gravel floor: the inside of the first face plus a tongue out of the mouth, ragged edge
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        deg = math.degrees(a)
        if deg > 180:
            deg -= 360
        k = rr.uniform(0.96, 1.04)
        if -150 < deg < -30:
            rx, ry = 40 * k, 56 * k     # the mouth: gravel spreads out south
        else:
            rx, ry = (RXS[0] + 1.5) * k, (RYS[0] + 1.5) * k
        pts.append((CX + rx * math.cos(a), CY + ry * math.sin(a), 0.03))
    poly('zwir', pts)
    # dust and darker gravel patches, grass creeping in from the edges
    for i in range(16):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(0.15, 0.85)
        x, y = CX + 34 * d * math.cos(a), CY - 8 + 44 * d * math.sin(a)
        if zone(x, y) != 0 or (abs(x) < 12 and y < -22):
            continue
        s = rr.uniform(3, 7)
        ks = [rr.uniform(0.7, 1.2) for j in range(8)]
        q = [(x + s * ks[j] * math.cos(2 * math.pi * j / 8), y + s * ks[j] * 0.8 * math.sin(2 * math.pi * j / 8),
              0.05 + 0.007 * i) for j in range(8)]
        poly('zwir2' if i % 2 else 'kamien2', q)
    for i in range(14):
        a = rr.uniform(-math.pi * 0.95, -math.pi * 0.05) if i % 3 else rr.uniform(0, math.pi)
        x, y = CX + rr.uniform(32, 42) * math.cos(a), CY + rr.uniform(34, 55) * math.sin(a)
        if i % 3 == 0:
            x, y = CX + RXS[0] * 0.94 * math.cos(a), CY + RYS[0] * 0.94 * math.sin(a)
        if abs(x) < 13 and y < -22:
            continue
        s = rr.uniform(2.5, 5.0)
        ks = [rr.uniform(0.45, 1.25) for j in range(12)]
        q = [(x + s * ks[j] * math.cos(2 * math.pi * j / 12), y + s * ks[j] * math.sin(2 * math.pi * j / 12),
              0.17 + 0.007 * i) for j in range(12)]
        poly(rr.choice(['trawa', 'trawa2', 'trawa2']), q)
    # the approach road (old cart track) from the south into the mouth, ragged edges, flush with the floor
    L, Rr = [], []
    for i in range(13):
        t = i / 12
        y = -68 + 42 * t
        x = 3 * math.sin(t * 2.2) - 1
        w = 4.2 + 0.7 * math.sin(i * 1.7) + rr.uniform(-0.4, 0.4)
        L.append((x - w - rr.uniform(0, 0.6), y, 0.045))
        Rr.append((x + w + rr.uniform(0, 0.6), y, 0.045))
    strip('ziemia', L, Rr, closed=False)
    for i in range(10):    # pebbles on the track
        t = rr.uniform(0.05, 0.95)
        x = 3 * math.sin(t * 2.2) - 1 + rr.uniform(-3.5, 3.5)
        rock('kamien_c', (x, -68 + 42 * t, 0.1), (0.45, 0.35, 0.25), 900 + i, 6, flat=0.3)


def rubble():
    global G
    G = 'bloki'
    rr = random.Random(14)
    # fallen boulders and scree at the feet of the faces
    for i in range(26 if not V2 else 38):
        k = rr.randrange(NT)
        a = rr.uniform(A0 + 10, A1 - 10)
        if 60 < a < 100 and k == 0:
            continue  # keep the adit's mouth clear
        f = fall(a)
        x, y = ep(RXS[k] - rr.uniform(1.2, 3.5), RYS[k] - rr.uniform(1.2, 3.5), a)
        z = HS[k - 1] * fall(a) if k else 0.0
        s = rr.uniform(0.7, 1.9)
        rock(rr.choice(['kamien2', 'kamien_c', 'kamien']), (x, y, z + s * 0.35), (s * 1.3, s, s * 0.8), 500 + i, 9, flat=0.4)
        for j in range(3):
            rock('kamien_c', (x + rr.uniform(-2.5, 2.5), y + rr.uniform(-2.5, 2.5), z + 0.15), (0.5, 0.4, 0.35), 600 + i * 3 + j, 6, flat=0.3)


# ---------------------------------------------------------------- cut blocks, saw table
def block(m, c, s, rz, rr):
    x, y, z = c
    box(m, (x, y, z + s[2] / 2), s, (0, 0, rz))
    # chisel-dressed edge: a thin darker plinth on the bottom
    if rr.random() < 0.4:
        box('kamien_c', (x, y, z + 0.12), (s[0] + 0.08, s[1] + 0.08, 0.24), (0, 0, rz))


def block_heap(c, rz, rows, seed):
    """Neat stack of dressed blocks: rows of (count) from the bottom, each row set back."""
    rr = random.Random(seed)
    x, y, z = c
    with place((x, y, z), rz=rz):
        zz = 0.0
        for r_, cnt in enumerate(rows):
            h = 1.6
            for j in range(cnt):
                bx = (j - (cnt - 1) / 2) * 2.6 + rr.uniform(-0.15, 0.15)
                block(rr.choice(STONES + ['kamien3']), (bx, rr.uniform(-0.2, 0.2), zz), (2.4, 3.6, h), rr.uniform(-0.06, 0.06), rr)
            zz += h
        # one block toppled off the stack
        block(rr.choice(STONES), (len(rows) and rows[0] * 1.4 + 1.2, -2.6, 0), (2.4, 3.6, 1.6), 0.6, rr)


def cut_blocks():
    global G
    G = 'bloki'
    if V2:
        block_heap((-20.0, 21.0, 0), 0.9, (3, 2, 1), 21)
        block_heap((-29.5, 1.0, 0), -1.2, (3, 2), 22)
    else:
        block_heap((-27.0, 22.0, 0), 0.5, (4, 3, 2), 21)
        block_heap((-33.0, 2.0, 0), -1.2, (3, 2), 22)
    block_heap((-38.0, -24.0, 0), 0.3, (3, 2, 1), 23)
    block_heap((27.0, -16.0, 0), 1.4, (2, 1), 24)
    # on the terraces
    heaps = ((140, 1, (3, 2), 25), (45, 2, (2, 1), 26), (165, 2, (2,), 27), (110, 1, (2, 1), 28))
    if V2:
        heaps = ((152, 1, (3, 2), 25), (38, 2, (2, 1), 26), (172, 2, (2,), 27), (92, 3, (2, 1), 28), (22, 3, (2,), 30),
                 (132, 4, (2,), 32))
    for a, k, rows, sd in heaps:
        x, y, rz = frame_at(RXS[k] - (4.2 if not V2 else 3.4), RYS[k] - (4.2 if not V2 else 3.4), a)
        block_heap((x, y, HS[k - 1] * fall(a)), rz, rows, sd)
    # loose blocks on the plaza edges
    rr = random.Random(29)
    loose = ((-18, 30), (16, 33), (-36, -10), (34, -4), (-14, -40), (22, -38), (-30, 30))
    if V2:
        loose = ((-16, 29), (13, 30), (-36, -10), (31, -4), (-14, -40), (22, -38), (-30, -34))
    for (x, y) in loose:
        block(rr.choice(STONES), (x, y, 0), (rr.uniform(2, 3), rr.uniform(2.6, 4), rr.uniform(1.2, 2)), rr.uniform(0, 3), rr)


def saw_table(c, rz):
    """Broken stone-cutting table: plank top tilted on a snapped leg, a half-sawn block, the frame saw on the ground."""
    global G
    G = 'bloki'
    rr = random.Random(31)
    with place(c, rz=rz):
        # legs (front-left one snapped short), top tilted towards it
        for (lx, ly, h) in ((-3.0, -1.4, 0.9), (3.0, -1.4, 2.6), (-3.0, 1.4, 2.2), (3.0, 1.4, 2.6)):
            box('drewno', (lx, ly, h / 2), (0.6, 0.6, h))
        hull('deski', [(sx * 3.5, sy * 1.9, (2.6 if sx > 0 else (1.1 if sy < 0 else 2.2)) + dz)
                       for sx in (-1, 1) for sy in (-1, 1) for dz in (0, 0.35)])
        box('belki', (0, -1.4, 1.0), (5.6, 0.35, 0.35))
        # the half-sawn block slid to the low end: two halves on a common base, the kerf between them
        with place((1.0, 0.2, 2.85), ry=-0.16):
            boxr('kamien3', -1.6, 1.6, -1.2, 1.2, 0, 0.9)
            boxr('kamien', -1.6, -0.09, -1.2, 1.2, 0.9, 2.2)
            boxr('kamien', 0.09, 1.6, -1.2, 1.2, 0.9, 2.1)
        # stone dust heap under the table
        cyl('kamien3', (0.5, 0.2, 0), 2.2, 0.35, 7, 1.0)
        # the frame saw lying on the ground beside it, one end stile snapped
        with place((0.5, -4.6, 0.12), rz=0.12):
            box('drewno', (0, 1.1, 0), (7.0, 0.25, 0.25))
            box('metal', (0, -1.1, 0), (6.6, 0.12, 0.05))
            box('drewno', (0, -1.1, 0.02), (7.0, 0.22, 0.12))
            box('drewno', (-3.4, 0, 0), (0.3, 2.6, 0.28))
            box('drewno', (3.2, 0.6, 0.05), (0.3, 1.2, 0.28), (0, 0, 0.5))
            box('drewno', (0, 0, 0), (0.18, 2.2, 0.18))
        # wedges and a mallet
        for j in range(3):
            hull('metal', [(-2.8 + j * 0.7 + dx, -3.0 + dy, dz) for dx, dy, dz in
                           ((0, 0, 0), (0.4, 0, 0), (0, 0.25, 0), (0.4, 0.25, 0), (0.2, 0, 0.6), (0.2, 0.25, 0.6))])
        limb('drewno', (-4.6, -2.0, 0.2), (-3.0, -3.4, 0.2), 0.12, 0.12, 4)
        box('stare', (-4.8, -1.8, 0.45), (0.9, 0.9, 1.3), (0, 1.57, 0.7))


# ---------------------------------------------------------------- the adit, track and carts
ADIT_A = 82.0


def cart(c, rz, rx=0.0, ry=0.0, load=True):
    with place(c, rz=rz, rx=rx, ry=ry):
        hull('rdza', [(sx * w, sy * l, z) for sx in (-1, 1) for sy in (-1, 1)
                      for (w, l, z) in ((1.05, 1.5, 0.75), (1.4, 1.9, 2.5))])
        hull('czern', [(sx * 1.2, sy * 1.65, 2.52) for sx in (-1, 1) for sy in (-1, 1)] +
             [(sx * 1.0, sy * 1.4, 1.4) for sx in (-1, 1) for sy in (-1, 1)])
        for zb in (1.2, 2.2):
            hull('metal', [(sx * (1.12 + (zb - 0.75) * 0.17 + 0.06), sy * (1.55 + (zb - 0.75) * 0.23 + 0.06), zb + dz)
                           for sx in (-1, 1) for sy in (-1, 1) for dz in (-0.12, 0.12)])
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl('metal', (sx * 1.05, sy * 1.05, 0.55), 0.5, 0.25, 8, None, (0, math.pi / 2, 0))
        if load:
            blob('ruda', (0, 0, 2.5), (1.15, 1.6, 0.55), 41, 12)
            blob('ruda2', (0.4, 0.5, 2.8), (0.45, 0.5, 0.3), 42, 8)


def adit():
    global G
    G = 'sztolnia'
    x, y, rz = frame_at(RXS[0], RYS[0], ADIT_A)
    with place((x, y, 0), rz=rz):
        # rock brow and buttresses around the portal, standing out of the face
        hull('kamien_c', [(-6.5, -2.4, -0.5), (6.5, -2.4, -0.5), (-6.5, 3, -0.5), (6.5, 3, -0.5),
                          (-5.5, -2.2, 5.6), (5.5, -2.2, 5.6), (-6, 3, 6.4), (6, 3, 6.4), (-3, -1.5, 7.2), (3, -1, 7.4)])
        # dark mouth (drawn in front of the brow) and its floor
        boxr('czern', -2.6, 2.6, -2.5, -2.3, 0, 5.0)
        boxr('zwir2', -2.8, 2.8, -3.6, -2.4, 0, 0.1)
        # timber portal: two posts and a cap, with two short knee braces in the corners
        for sx in (-1, 1):
            box('drewno', (sx * 3.05, -2.75, 2.85), (0.9, 0.9, 5.7))
            beam('belki', (sx * 3.0, -3.0, 4.2), (sx * 1.9, -3.0, 5.3), 0.4)
        box('drewno', (0, -2.8, 6.1), (7.4, 1.1, 1.0))
        # boards nailed across, the bottom ones broken off (a gap a kobold could squeeze through)
        for j, (z, tilt, w) in enumerate(((4.4, 0.05, 5.6), (3.4, -0.08, 5.4), (2.4, 0.1, 4.2))):
            box(['stare', 'stare2', 'deski'][j], (0.3 if j == 2 else 0, -3.35, z), (w, 0.22, 0.75), (0, tilt, 0))
            for sx in (-1, 1):
                box('metal', (sx * (w / 2 - 0.35), -3.5, z), (0.16, 0.1, 0.16), (0, tilt, 0))
        box('stare2', (-1.6, -3.4, 0.25), (2.2, 0.22, 0.6), (0, 0, 0.3))      # a fallen board on the ground
        # two lantern posts at the mouth
        for sx in (-1, 1):
            box('belki', (sx * 5.0, -4.8, 1.6), (0.5, 0.5, 3.2))
            box('belki', (sx * 5.0, -4.8, 3.3), (0.8, 0.8, 0.2))
            lantern((sx * 5.0, -4.8, 3.9), 0.9)
        # a plain weathered board on the cap
        box('stare', (0, -3.45, 6.1), (2.4, 0.15, 0.8))
    return x, y, rz


def track(ax, ay, arz):
    """Rails from the adit across the floor, curving south-west, sleepers under them; carts."""
    global G
    G = 'sztolnia'
    # direction out of the adit = local -Y
    dx, dy = math.sin(arz), -math.cos(arz)
    P0 = Vector((ax + dx * 3.0, ay + dy * 3.0))
    P1 = Vector((ax + dx * 20.0, ay + dy * 20.0))
    P2 = Vector((-9.0, 0.0))
    pts = []
    N = 26
    for i in range(N + 1):
        t = i / N
        p = (1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2
        pts.append(p)
    for i, p in enumerate(pts):
        if i == len(pts) - 1:
            tng = (p - pts[i - 1]).normalized()
        else:
            tng = (pts[i + 1] - p).normalized()
        nrm = Vector((-tng.y, tng.x))
        if i % 1 == 0:
            a = math.atan2(tng.y, tng.x)
            box('stare2' if i % 3 else 'drewno', (p.x, p.y, 0.15), (0.6, 3.2, 0.3), (0, 0, a))
        if i > 0:
            q = pts[i - 1]
            tq = (p - q).normalized()
            nq = Vector((-tq.y, tq.x))
            for s in (-1, 1):
                a_ = q + nq * s * 1.0
                b_ = p + nrm * s * 1.0
                if i == len(pts) - 1 and s == 1:
                    b_ = q + nq * s * 1.0 + tq * 0.8 + nq * 0.4   # the end of one rail bent up and out
                    beam('metal', (a_.x, a_.y, 0.38), (b_.x, b_.y, 0.8), 0.2)
                    continue
                beam('metal', (a_.x, a_.y, 0.38), (b_.x, b_.y, 0.38), 0.2)
    # an upright cart in the adit's mouth, half full
    p = pts[2]
    t = (pts[3] - pts[1]).normalized()
    cart((p.x, p.y, 0.1), math.atan2(t.y, t.x) - math.pi / 2)
    # the overturned cart off the end of the rails, on its side, ore spilled out
    end = pts[-1]
    t = (pts[-1] - pts[-3]).normalized()
    cx, cy = end.x + t.x * 4.0 + 1.0, end.y + t.y * 4.0 - 1.5
    cart((cx, cy, 1.55), math.atan2(t.y, t.x) + 0.4, ry=1.75, load=False)
    rr = random.Random(43)
    for j in range(14):
        a = rr.uniform(-1.2, 1.2) + math.atan2(t.y, t.x) + 0.4 + math.pi
        d = rr.uniform(1.5, 5.0)
        s = rr.uniform(0.35, 0.8)
        rock('ruda2' if j % 4 == 0 else 'ruda', (cx + d * math.cos(a), cy + d * math.sin(a), s * 0.3), (s, s * 0.8, s * 0.6),
             700 + j, 6, flat=0.4)
    blob('ruda', (cx + 2.5 * math.cos(math.atan2(t.y, t.x) + 0.4 + math.pi), cy + 2.5 * math.sin(math.atan2(t.y, t.x) + 0.4 + math.pi), 0),
         (2.2, 1.6, 0.6), 44, 12)
    # a loose wheel
    cyl('metal', (cx - 3.5, cy + 3.0, 0.0), 0.5, 0.25, 8)


# ---------------------------------------------------------------- scaffolds, ramp, ladders
def ladder(a, b, w=1.4, rung=0.9):
    a, b = Vector(a), Vector(b)
    d = b - a
    side = Vector((-d.y, d.x, 0))
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side = side.normalized() * w / 2
    for s in (-1, 1):
        beam('drewno', a + side * s, b + side * s, 0.22)
    n = int(d.length / rung)
    for i in range(1, n):
        p = a + d * (i / n)
        beam('stare', p - side * 1.0, p + side * 1.0, 0.14)


def scaffold(a, k, nb, decks, bay=4.2):
    """Timber scaffold standing on tier k-1's top against tier k's face at angle a: nb bays, deck heights (relative);
    posts end at the top rail; braces in one direction only."""
    global G
    G = 'rusztowanie'
    x, y, rz = frame_at(RXS[k], RYS[k], a)
    base = HS[k - 1] * fall(a) if k else 0.0
    top = decks[-1]
    with place((x, y, base), rz=rz):
        W = nb * bay
        xs = [-W / 2 + i * bay for i in range(nb + 1)]
        for px in xs:
            box('drewno', (px, -0.6, (top + 0.2) / 2), (0.45, 0.45, top + 0.2))
            box('drewno', (px, -4.2, (top + 1.25) / 2), (0.45, 0.45, top + 1.25))
            box('kamien_c', (px, -4.2, 0.1), (0.9, 0.9, 0.3))
        for z in decks:
            for px in xs:   # cross-beams under the decks (inside, perpendicular to the face)
                box('belki', (px, -2.4, z - 0.35), (0.35, 4.4, 0.35))
            for j in range(4):
                yy = -0.95 - j * 0.85
                box(['deski', 'stare', 'deski', 'stare2'][j], (0, yy, z), (W + 0.6, 0.8, 0.22), (0.0, 0.0, 0.004 * (j - 1.5)))
        # top rail on the front posts (the posts end at it) and a rail along the face
        box('belki', (0, -4.2, top + 1.25), (W + 0.5, 0.35, 0.35))
        # braces, all leaning the same way
        for i in range(nb):
            beam('belki', (xs[i] + 0.2, -4.45, 0.3), (xs[i + 1] - 0.2, -4.45, decks[0] - 0.5), 0.22)
        # ladders: ground to the first deck, deck to deck (alternate ends)
        zs = [0.0] + list(decks)
        for j in range(len(decks)):
            lx = (-W / 2 + 1.4) if j % 2 == 0 else (W / 2 - 1.4)
            ladder((lx, -5.6, zs[j]), (lx, -4.3, zs[j + 1] + 1.0))
        # a lantern on the top rail's middle post and on one end
        lantern((xs[len(xs) // 2], -4.2, top + 1.95), 0.8)
        # a bucket and a coil of rope on the top deck
        cyl('stare2', (W / 2 - 1.6, -2.0, top + 0.1), 0.5, 0.8, 7, 0.6)
        cyl('lina', (-W / 2 + 2.2, -1.6, top + 0.1), 0.6, 0.3, 7, 0.55)


def timber_ramp(a_lo, a_hi):
    """Timber ramp along a face from the floor (a_lo) up to the first terrace (a_hi); posts under it, a handrail."""
    global G
    G = 'rusztowanie'
    inset = 3.2
    x0, y0 = ep(RXS[0] - inset, RYS[0] - inset, a_lo)
    x1, y1 = ep(RXS[0] - 1.2, RYS[0] - 1.2, a_hi)
    z1 = HS[0] * fall(a_hi) + 0.1
    P0, P1 = Vector((x0, y0, 0.15)), Vector((x1, y1, z1))
    d = P1 - P0
    L = d.length
    t = Vector((d.x, d.y, 0)).normalized()
    nrm = Vector((-t.y, t.x, 0))
    # which side faces the plaza: the one further from the centre-ish is the wall side
    mid = (P0 + P1) / 2
    if (mid.xy + nrm.xy * 2 - Vector((CX, CY))).length > (mid.xy - Vector((CX, CY))).length:
        nrm = -nrm   # nrm now points to the plaza
    n = int(L / 1.0)
    yaw = math.atan2(t.y, t.x)
    pitch = math.atan2(d.z, Vector((d.x, d.y)).length)
    for i in range(n):
        p = P0 + d * ((i + 0.5) / n)
        box(['deski', 'stare', 'deski', 'stare2'][i % 4], (p.x, p.y, p.z), (L / n + 0.05, 4.6, 0.25), (0, -pitch, yaw))
    # stringers
    for s in (-2.2, 2.2):
        beam('belki', P0 + nrm * s - Vector((0, 0, 0.3)), P1 + nrm * s - Vector((0, 0, 0.3)), 0.35, 0.5)
    # posts every ~4 studs, under the outer stringer and the inner one; the outer ones carry the handrail
    m = max(2, int(L / 4.2))
    tops = []
    for i in range(1, m + 1):
        p = P0 + d * (i / m)
        if p.z > 0.6:
            for s in (-2.2, 2.2):
                q = p + nrm * s
                box('drewno', (q.x, q.y, (q.z - 0.3) / 2), (0.4, 0.4, q.z - 0.3))
        q = p + nrm * 2.35
        box('drewno', (q.x, q.y, q.z + 0.55), (0.32, 0.32, 1.1))
        tops.append(q + Vector((0, 0, 1.15)))
    q0 = P0 + nrm * 2.35 + Vector((0, 0, 1.15))
    box('drewno', (q0.x, q0.y, (q0.z + 0.0) / 2), (0.32, 0.32, q0.z))
    tops = [q0] + tops
    for i in range(len(tops) - 1):
        beam('belki', tops[i], tops[i + 1], 0.24)
    # cleats across the planks
    for i in range(1, n, 2):
        p = P0 + d * (i / n)
        box('belki', (p.x, p.y, p.z + 0.18), (0.18, 4.2, 0.14), (0, -pitch, yaw))
    # lantern post at the foot
    f = P0 - t * 1.5 + nrm * 3.4
    box('belki', (f.x, f.y, 1.6), (0.5, 0.5, 3.2))
    lantern((f.x, f.y, 3.7), 0.9)


def ladders():
    global G
    G = 'rusztowanie'
    # top terrace ladders (tier 2 face, 5.5 high), and one from the floor to terrace 1 in the west
    lst = ((95, 2), (150, 2), (30, 2), (172, 0), (60, 1))
    if V2:
        lst = ((104, 3), (160, 3), (30, 2), (78, 2), (68, 1), (14, 3), (122, 4))
    for a, k in lst:
        x, y, rz = frame_at(RXS[k], RYS[k], a)
        base = HS[k - 1] * fall(a) if k else 0.0
        top = HS[k] * fall(a)
        with place((x, y, base), rz=rz):
            ladder((0, -1.9, 0), (0, -0.25, top - base + 1.1), 1.5)
            box('stare', (0, -0.1, top - base + 0.05), (2.2, 1.2, 0.2))


# ---------------------------------------------------------------- worker's hut, tools
def tool_rack(c, rz, seed):
    rr = random.Random(seed)
    with place(c, rz=rz):
        for sx in (-1, 1):
            box('belki', (sx * 2.2, 0, 1.4), (0.4, 0.4, 2.8))
        box('drewno', (0, 0, 2.65), (4.8, 0.35, 0.3))
        box('drewno', (0, 0.15, 1.0), (4.0, 0.25, 0.22))
        for j in range(5):
            x = -1.6 + j * 0.8 + rr.uniform(-0.1, 0.1)
            kind = j % 3
            lean = rr.uniform(0.18, 0.3)
            b = Vector((x, -0.25, 2.65))
            a = Vector((x + rr.uniform(-0.3, 0.3), -1.0 - lean * 2, 0.0))
            limb('drewno', a, b + Vector((0, 0, 0.5)), 0.1, 0.09, 4)
            top = b + Vector((0, 0, 0.5))
            if kind == 0:      # pick head, curved, across the handle top
                beam('metal', top + Vector((-0.9, 0, -0.15)), top + Vector((0, 0, 0.1)), 0.16)
                beam('metal', top + Vector((0, 0, 0.1)), top + Vector((0.9, 0, -0.2)), 0.16)
            elif kind == 1:    # sledge
                box('metal', tuple(top + Vector((0, 0, 0.1))), (0.8, 0.45, 0.45))
            else:              # shovel blade at the bottom
                box('metal', tuple(a + Vector((0, 0, 0.45))), (0.8, 0.12, 1.0), (lean, 0, 0))


def hut():
    global G
    G = 'chata'
    rr = random.Random(51)
    cx, cy, rz = 41.0, -27.0, math.radians(-120)
    W, D, H = 10.0, 8.0, 5.6
    with place((cx, cy, 0), rz=rz):
        # stone footing
        boxr('kamien_c', -W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, -0.5, 0.6)
        # vertical plank walls
        for side in (-1, 1):
            boxr('deski', -W / 2, W / 2, side * D / 2 - 0.25, side * D / 2 + 0.25, 0.6, H)
            boxr('stare', side * W / 2 - 0.25, side * W / 2 + 0.25, -D / 2, D / 2, 0.6, H)
        for i in range(11):
            xx = -W / 2 + 0.5 + i * 0.9
            box('stare2', (xx, -D / 2 - 0.3, 3.1), (0.12, 0.06, 4.9))
        # corner posts, sill and wall plate
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('belki', (sx * W / 2, sy * D / 2, H / 2 + 0.3), (0.7, 0.7, H - 0.6 + 0.2))
        for sy in (-1, 1):
            box('belki', (0, sy * D / 2, H + 0.1), (W + 0.8, 0.7, 0.5))
        # door with a plank door ajar, step stone
        boxr('czern', -1.5, 1.5, -D / 2 - 0.32, -D / 2 - 0.28, 0.6, 4.6)
        box('drzwi', (-2.3, -D / 2 - 1.2, 2.6), (0.25, 2.8, 4.0), (0, 0, 0.35))
        box('belki', (0, -D / 2 - 0.4, 4.8), (3.8, 0.4, 0.45))
        for sx in (-1, 1):
            box('belki', (sx * 1.7, -D / 2 - 0.4, 2.7), (0.4, 0.4, 4.2))
        boxr('kamien', -1.8, 1.8, -D / 2 - 1.6, -D / 2 - 0.4, 0, 0.6)
        # side window: warm glow inside, one shutter open, one closed (no mullion)
        boxr('okno', W / 2 + 0.2, W / 2 + 0.3, -1.0, 1.0, 2.6, 4.2)
        boxr('belki', W / 2 + 0.2, W / 2 + 0.45, -1.3, 1.3, 2.3, 2.55)
        box('drzwi', (W / 2 + 0.4, 1.75, 3.4), (0.15, 1.5, 1.8))
        box('drzwi', (W / 2 + 1.1, -1.9, 3.4), (1.3, 0.15, 1.8), (0, 0, 0.3))
        # gable roof (shingles), gable boards, ridge
        pitch = 0.62
        hw = W / 2 + 1.0
        hd = D / 2 + 1.4
        rise = hd * math.tan(pitch)
        for side in (-1, 1):
            hull('dach', [(sx * hw, yy, zz) for sx in (-1, 1) for (yy, zz) in ((side * hd, H + 0.3), (0, H + 0.3 + rise),
                                                                     (side * hd, H + 0.75), (0, H + 0.75 + rise))])
            for j in range(4):   # shingle courses
                tt = (j + 0.5) / 4
                yy = side * hd * (1 - tt)
                zz = H + 0.78 + rise * tt
                box('dach2', (0, yy, zz), (2 * hw + 0.1, 0.25, 0.14), (-side * pitch, 0, 0))
        for sx in (-1, 1):
            hull('stare', [(sx * W / 2 + d, yy, zz) for d in (-0.2, 0.2) for (yy, zz) in
                           ((-D / 2, H + 0.3), (D / 2, H + 0.3), (0, H + 0.3 + (D / 2) * math.tan(pitch)))])
        box('belki', (0, 0, H + 0.9 + rise), (2 * hw + 0.4, 0.5, 0.5))
        # stone chimney at the back
        boxr('kamien_c', -W / 2 + 1.0, -W / 2 + 2.6, D / 2 - 1.0, D / 2 + 0.8, 0, H + rise + 1.2)
        # lean-to woodpile at the side
        for j in range(9):
            r_ = j // 3
            limb('kora', (-W / 2 - 1.8, -2.2 + (j % 3) * 0.75 + r_ * 0.35, 0.35 + r_ * 0.62),
                 (-W / 2 - 0.4, -2.2 + (j % 3) * 0.75 + r_ * 0.35, 0.35 + r_ * 0.62), 0.33, 0.33, 6)
        # barrels, crates by the door, lantern post
        barrel((3.4, -D / 2 - 1.6, 0), 2.6, 1.0, lid='stare')
        barrel((4.9, -D / 2 - 0.9, 0), 2.4, 0.95, lid='stare')
        crate((-3.9, -D / 2 - 1.7, 1.0), 2.0, 0.3)
        crate((-4.2, -D / 2 - 1.6, 2.95), 1.7, 0.9)
        box('belki', (2.2, -D / 2 - 3.2, 1.7), (0.5, 0.5, 3.4))
        lantern((2.2, -D / 2 - 3.2, 3.95), 0.9)
        # grindstone
        cyl('kamien2', (-6.8, -D / 2 - 1.0, 1.2), 1.2, 0.5, 10, None, (math.pi / 2, 0, 0))
        boxr('belki', -7.6, -6.0, -D / 2 - 1.5, -D / 2 - 0.5, 0, 0.9)
        tool_rack((W / 2 + 3.2, -1.0, 0), math.pi / 2, 61)
    # a second rack under the scaffold
    G = 'chata'
    if V2:
        x, y, rzz = frame_at(RXS[0] - 3.5, RYS[0] - 3.5, 99)
    else:
        x, y, rzz = frame_at(RXS[0] - 7.5, RYS[0] - 7.5, 150)
    tool_rack((x, y, 0), rzz, 62)


def lantern_posts():
    global G
    G = 'latarnie'
    for (x, y) in ((-8.5, -47.0), (6.5, -36.0), (-32.0, -14.0), (31.0, 6.0), (-12.0, 26.0)):
        box('belki', (x, y, 1.8), (0.55, 0.55, 3.6))
        box('belki', (x, y, 3.65), (0.9, 0.9, 0.2))
        box('kamien_c', (x, y, 0.2), (1.1, 1.1, 0.5))
        lantern((x, y, 4.25), 0.95)


# ---------------------------------------------------------------- greenery
def tuft(c, s, rr):
    x, y, z = c
    for j in range(rr.randint(3, 5)):
        a = rr.uniform(0, 6.28)
        h = s * rr.uniform(0.8, 1.5)
        lx, ly = math.cos(a) * 0.35 * s, math.sin(a) * 0.35 * s
        limb(rr.choice(['trawa', 'trawa3', 'trawa2']), (x + lx * 0.4, y + ly * 0.4, z - 0.1),
             (x + lx * 1.6, y + ly * 1.6, z + h), 0.22 * s, 0.0, 3)


def flower(c, rr):
    """Clump of wildflowers: a few leaf blades and 4-6 small heads on invisible-short stems."""
    x, y, z = c
    col = rr.choice(['kwiat_z', 'kwiat_z', 'kwiat_b', 'kwiat_b', 'kwiat_f', 'kwiat_o', 'kwiat_n'])
    limb('trawa2', (x, y, z - 0.1), (x + rr.uniform(-0.3, 0.3), y + rr.uniform(-0.3, 0.3), z + 0.9), 0.3, 0.0, 3)
    for j in range(rr.randint(4, 6)):
        fx, fy = x + rr.uniform(-0.9, 0.9), y + rr.uniform(-0.9, 0.9)
        h = rr.uniform(0.5, 1.2)
        s = rr.uniform(0.16, 0.24)
        hull(col, [(fx - s, fy - s * 0.6, z + h), (fx + s, fy - s * 0.6, z + h), (fx, fy + s, z + h),
                   (fx, fy, z + h - 0.35)])


def bush(c, s, seed):
    x, y, z = c
    rr = random.Random(seed)
    for j in range(2):
        blob(rr.choice(['lisc', 'lisc2', 'lisc3']), (x + rr.uniform(-0.6, 0.6) * s, y + rr.uniform(-0.6, 0.6) * s,
                                                     z + 0.6 * s), (1.3 * s, 1.1 * s, 0.9 * s), seed * 3 + j, 10)


def tree(c, h, seed, birch=False):
    x, y, z = c
    rr = random.Random(seed)
    lean = (rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8))
    top = (x + lean[0], y + lean[1], z + h)
    limb('brzoza' if birch else 'kora', (x, y, z - 0.5), top, 0.45 if birch else 0.6, 0.25, 6)
    for j in range(3 if birch else 4):
        a = rr.uniform(0, 6.28)
        r_ = rr.uniform(0.8, 2.2)
        blob(rr.choice(['lisc', 'lisc2', 'lisc3']),
             (top[0] + r_ * math.cos(a), top[1] + r_ * math.sin(a), top[2] + rr.uniform(-1.5, 1.5)),
             (rr.uniform(2.0, 3.0), rr.uniform(2.0, 3.0), rr.uniform(1.7, 2.6) * (1.25 if birch else 1.0)), seed * 7 + j, 14)


def greenery():
    global G
    rr = random.Random(71)
    G = 'trawa'
    n = 0
    tries = 0
    while n < (270 if not V2 else 225) and tries < 6000:
        tries += 1
        x, y = rr.uniform(-70, 70), rr.uniform(-62, 72)
        zn = zone(x, y)
        if zn < 0:
            continue
        if zn == 0:
            # floor: only near the faces and at the mouth's sides, never on the open plaza
            near = face_dist(x, y, 0) < 4.5 and ((x - CX) / RXS[0]) ** 2 + ((y - CY) / RYS[0]) ** 2 < 1
            side = abs(x) > 30 or y < -45
            if not (near or side) or (abs(x) < 8 and y < -24):
                continue
        elif 1 <= zn <= NT:
            if face_dist(x, y, zn) < 0.6:
                continue
        if math.hypot(x - 41, y + 27) < 9:
            continue
        tuft((x, y, ground_z(x, y)), rr.uniform(0.7, 1.3), rr)
        n += 1
    G = 'kwiaty'
    n = 0
    tries = 0
    while n < (150 if not V2 else 135) and tries < 6000:
        tries += 1
        x, y = rr.uniform(-70, 70), rr.uniform(-62, 72)
        zn = zone(x, y)
        if zn <= 0 and not (zn == 0 and (abs(x) > 32 or y < -46) and ((x / 70) ** 2 + ((y - 8) / 64) ** 2) < 1):
            continue
        if 1 <= zn <= NT and face_dist(x, y, zn) < 0.8:
            continue
        if math.hypot(x - 41, y + 27) < 9 or (abs(x) < 8 and y < -24):
            continue
        flower((x, y, ground_z(x, y)), rr)
        n += 1
    G = 'drzewa'
    bl = ((120, 1, 1.4), (60, 2, 1.2), (175, 2, 1.6), (15, 1, 1.1), (130, 3, 1.8), (40, 3, 1.5),
          (100, 3, 1.4), (190, 1, 1.2), (-10, 2, 1.3), (85, 1, 1.0))
    if V2:
        bl = ((120, 1, 1.4), (70, 2, 1.2), (175, 2, 1.6), (15, 1, 1.1), (130, 5, 1.8), (36, 5, 1.5), (100, 5, 1.4),
              (190, 1, 1.2), (-10, 2, 1.3), (85, 3, 1.0), (150, 4, 1.3), (25, 4, 1.2), (64, 4, 1.0), (176, 4, 1.2))
    for i, (a, k, s) in enumerate(bl):
        x, y = ep(RXS[k] - 2.5, RYS[k] - 2.5, a) if k < NT else ep(RXS[NT] + 3, RYS[NT] + 3, a)
        bush((x, y, ground_z(x, y)), s, 80 + i)
    for (x, y, s) in ((-46, -40, 1.6), (-52, -22, 1.3), (50, -44, 1.5), (55, -14, 1.2), (-40, -50, 1.1), (28, -52, 1.2)):
        bush((x, y, 0), s, int(abs(x * 7 + y)))
    tl = ((112, 3, 10.5, False), (62, 3, 9.0, True), (150, 3, 11.5, False),
          (178, 1, 7.0, True), (20, 2, 7.5, True), (8, 3, 9.5, False))
    if V2:
        tl = ((108, 5, 11.0, False), (66, 5, 9.5, True), (156, 5, 12.0, False), (182, 1, 7.0, True), (20, 2, 7.5, True),
              (6, 5, 10.0, False), (84, 4, 6.5, True), (186, 4, 7.0, True), (132, 5, 9.0, True), (40, 5, 10.5, False))
    for i, (a, k, h, birch) in enumerate(tl):
        x, y = ep(RXS[k] - 3.2, RYS[k] - 3.2, a) if k < NT else ep(RXS[NT] + 3.5, RYS[NT] + 3.5, a)
        tree((x, y, ground_z(x, y)), h, 90 + i, birch)
    for (x, y, h, birch) in ((-54, -36, 10.0, False), (52, -50, 8.5, True)):
        tree((x, y, 0), h, int(abs(x + y)), birch)


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    n = 72
    L0, L1, L2, L3 = [], [], [], []
    for i in range(n):
        a = 360.0 * i / n - 90
        f = fall(a)
        hb = RIM_OUT * f
        s = max(0.0, math.sin(math.radians(a)))
        x0, y0 = ep(ROX - 0.6, ROY - 0.6, a)
        x1, y1 = ep(ROX + 45, ROY + 40, a)
        x2, y2 = ep(ROX + 140, ROY + 120, a)
        x3, y3 = ep(ROX + 900, ROY + 900, a)
        L0.append((x0, y0, hb - 0.08))
        L1.append((x1, y1, hb + 12 * s ** 0.8 + 1.2 * math.sin(a * 0.2)))
        L2.append((x2, y2, 4 + 34 * s ** 1.2 + 3 * math.sin(a * 0.13)))
        L3.append((x3, y3, -2.0))
    strip('c_grass', L1, L0)
    strip('c_grass2', L2, L1)
    strip('c_hill', L3, L2)
    # road beyond the model to the south
    poly('c_road', [(-6, -68, 0.05), (4, -68, 0.05), (2, -240, 0.05), (-14, -240, 0.05)])
    # clumps of deciduous trees on the hills
    for k in range(60):
        a = rr.uniform(-80, 260)
        d = rr.uniform(95, 260)
        x, y = math.cos(math.radians(a)) * d * 1.1, CY + math.sin(math.radians(a)) * d
        if abs(x) < 20 and y < -60:
            continue
        z = 1 + 30 * max(0, math.sin(math.radians(a))) ** 1.1 * min(1, (d - 70) / 70)
        h = rr.uniform(9, 15)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.5), 0.7, 0.4, 5)
        blob('c_tree' if k % 2 else 'c_tree2', (x, y, z + h * 0.7), (h * 0.35, h * 0.35, h * 0.38), 3000 + k, 12)
    # far ridges and snowy peaks in the north (cool dusk)
    for k in range(12):
        x = -1400 + k * 250 + rr.uniform(-60, 60)
        y = 1300 + rr.uniform(-150, 150)
        h = rr.uniform(260, 420)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(200, 280), h, 6, 0.0, (0, 0, rr.uniform(0, 3)))
        cyl('c_snow', (x, y, h * 0.72 - 5), rr.uniform(200, 280) * 0.28 + 2, h * 0.28 + 1, 6, 0.0, (0, 0, rr.uniform(0, 3)))
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, ground_z(fx, fy)), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(-4.0, -12.0, 2.5), (-20.0, 41.5, 0.3)]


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
    bg.inputs['Strength'].default_value = 1.6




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
    sc.view_settings.exposure = float(arg('--exposure', '0.45'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.8
    sun.data.color = (1.0, 0.70, 0.50)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(64), 0, math.radians(-50)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.4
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
        ((-78.0, -90.0, 58.0), (2.0, 10.0, 4.0), 24, 'PERSP'),       # (1) 3/4 game camera from the south-west
        ((84.0, -86.0, 30.0), (-6.0, 18.0, 6.0), 22, 'PERSP'),        # (2) low from the south-east, the hut in front
        ((0.0, 4.0, 300.0), (0.0, 4.0001, 0.0), 0, 'ORTHO'),          # (3) top-down footprint
        ((1.0, -60.0, 5.0), (-2.0, 30.0, 6.5), 19, 'PERSP'),          # (4) player eye on the approach road
    ]
    if V2:
        shots = [
            ((-84.0, -98.0, 78.0), (2.0, 12.0, 8.0), 24, 'PERSP'),
            ((92.0, -92.0, 36.0), (-6.0, 20.0, 12.0), 22, 'PERSP'),
            ((0.0, 4.0, 300.0), (0.0, 4.0001, 0.0), 0, 'ORTHO'),
            ((1.0, -60.0, 5.0), (-2.0, 30.0, 13.0), 19, 'PERSP'),
        ]
    if arg('--dbg'):     # scratch close-up: --dbg x,y,z,tx,ty,tz,lens (writes <ver>_dbg.png, not committed)
        v = [float(c) for c in arg('--dbg').split(',')]
        shots = [(tuple(v[0:3]), tuple(v[3:6]), v[6], 'PERSP')]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 165.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%s.png' % (VER, 'dbg' if arg('--dbg') else i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    walls()
    moss()
    floor()
    rubble()
    cut_blocks()
    saw_table((-24.0, -2.0, 0.0), math.radians(70))
    ax, ay, arz = adit()
    track(ax, ay, arz)
    if V2:
        scaffold(128.0, 0, 4, (4.0, HS[0]))
        scaffold(112.0, 1, 3, (4.0, HS[1] - HS[0]))
        scaffold(142.0, 2, 3, (4.0, HS[2] - HS[1]))
        spur(167.0, 1901)
        overhang(140.0, 8.0, 6.5, 12.0, 1902)
        overhang(98.0, 6.0, 7.0, 9.0, 1904)
        overhang(18.0, 5.5, 6.5, 8.0, 1903)
        waterfall()
    else:
        scaffold(128.0, 0, 4, (3.5, HS[0]))
        scaffold(112.0, 1, 3, (3.5, HS[1] - HS[0]))
    timber_ramp(10.0, 44.0)
    ladders()
    hut()
    lantern_posts()
    greenery()
    sc = bpy.context.scene
    model = bpy.data.collections.new('stare_wyrobisko')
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
