"""Urwisko z Jaskinią v01 (swiat.urwisko-jaskini): the cliff and cave mouth of Mroczny Bór (Duskwood, lvl 20-45).

A towering dark slate cliff (about 58 studs over the forecourt at its crown) bends round a rocky forecourt like an
amphitheatre. In its foot a huge cave mouth, 20 studs wide and 19.5 high clear (the walk-in passage of Data/
CaveTunnels: 18 x 19 plus Tunnel.OPENING_PAD), with a dark lined interior 12 studs deep ending in a black veil where
the terrain's passage (Logic/CaveTunnel) continues to the hall with the portal. Three giant twisted trees stand on
the cliff's crown and pour their roots over the edge: two great roots frame the mouth, the rest snake down the
face. Ledges carry moss, ragged moss curtains hang from the lintel and the ledges (sheets, no ropes), water drips
from the lintel and a thin cascade runs down the east face into a pool; a stream flows out of the cave over the
forecourt. Glowing blue-green mushrooms (two giant ones flanking the mouth) and cyan crystal clusters light the
mouth. Old wooden barricades lie torn apart at its sides, bones of small animals (no blood) and spider webs between
the rocks and in the corners of the face, egg sacs on the stones. The forecourt is never flat: a raised rock shelf
in the west with a ramp, a stepped knoll in the east, boulders, three fallen trunks, scree at the foot; the middle
(about 50 x 50 studs) is left open for monsters (spiders or the area's kinds).

Units: 1 Blender unit = 1 stud. Origin = the centre of the cave mouth's floor at the face (the point of Data/Areas
`caves`); the forecourt and the approach are at -Y, the rock and the passage at +Y. Blender Z up, the GLB is Y up
(game: x, z, -y). One object per element group (urwisko_<group>), each with its own material slots, object origin
= bottom centre; the 1-stud marker cube `world_cave_cliff_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234]

Renders (Cycles, 1 thread): <ver>_1 hero 3/4 from the south-west, <ver>_2 3/4 game camera, <ver>_3 the mouth close
up, <ver>_4 player eye on the approach path. Ground, forest, far ridges, mist and figures are render-only.
Montage: python3 montage.py v01 "<tris>"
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
REF = 'world_cave_cliff_01'
PREFIX = 'urwisko_'

PAL = {
    # slate rock of the cliff, wet dark rock, the black of the passage
    'skala': '#4E545B', 'skala2': '#5C6168', 'skala3': '#454A51', 'skala_m': '#2E3437', 'ciemny': '#1A1D22',
    'mrok': '#050608', 'zwir': '#5F5A55', 'zwir2': '#6E6A64', 'kamyk': '#6B6F72',
    # moss and the cliff's grassy crown
    'mech': '#3F6136', 'mech2': '#4F6E45', 'mech3': '#34452F', 'mech_z': '#2C3D28',
    # roots, bark, dark canopy
    'kora': '#3B2E26', 'kora2': '#2E241E', 'korzen': '#4A3A2E', 'igly': '#1F3A29', 'igly2': '#24442F', 'igly3': '#2B4C35',
    # water
    'woda': '#17585F', 'woda_j': '#6FA4AE', 'kropla': '#7FC4D0',
    # glowing mushrooms and crystals
    'grzyb_n': '#BDB8A4', 'grzyb_g': '#4FE0C4', 'grzyb_g2': '#5AB8F0', 'grzyb_s': '#2F6F6A',
    'krysztal': '#7FF0E0', 'krysztal2': '#4AC8E8', 'krysztal_p': '#2A4A55',
    # old barricades
    'drewno': '#5E5246', 'deski': '#6E604E', 'belki': '#3F352C', 'drzazga': '#8A7A62', 'metal': '#1E1E22',
    'ogien': '#FFB35C',
    # bones, webs, egg sacs
    'kosc': '#D6CFBE', 'kosc2': '#BEB5A0', 'oczodol': '#1A1512', 'siec': '#C9CFD4', 'kokon': '#D9D6CC',
}
EMIT = {'grzyb_g': 2.4, 'grzyb_g2': 2.2, 'krysztal': 1.8, 'krysztal2': 1.6, 'ogien': 3.0, 'woda_j': 0.08}
ROUGH = {'woda': 0.08, 'woda_j': 0.15, 'kropla': 0.1, 'skala_m': 0.45, 'krysztal': 0.2, 'krysztal2': 0.2,
         'metal': 0.5, 'siec': 0.6}
METAL = {'metal': 0.5}
CTX = {'c_ground': '#232C1E', 'c_plateau': '#161C14', 'c_ground2': '#3A3429', 'c_path': '#4A4036', 'c_pine': '#1B3123', 'c_pine2': '#203C2A',
       'c_trunk': '#2A211B', 'c_rock': '#3A3F45', 'c_far': '#28314A', 'c_far2': '#212940', 'c_man': '#3C4560'}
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



# ---------------------------------------------------------------- cliff geometry
MOUTH_HW = 10.0      # half width of the clear mouth (CaveTunnels w 18 / 2 + Tunnel.OPENING_PAD 1)
MOUTH_H = 19.5       # clear height of the mouth (CaveTunnels h 19)
DEEP = 12.0          # depth of the dark lined interior (veil at its end)
XL = 66.0            # the cliff's half width


def yface(x, z=0.0):
    """y of the cliff face at x and height z: an arc whose wings come forward, leaning back as it rises."""
    return -0.0055 * x * x + 0.13 * z


def arch(x):
    """Underside of the mouth's rock brow: an arch from the jambs (clear height + 1) up to 27 in the middle."""
    t = min(1.0, abs(x) / (MOUTH_HW + 0.6))
    return MOUTH_H + 1.0 + 6.5 * math.cos(t * math.pi / 2) ** 0.8


def crest(x):
    """Height of the cliff's crown at x."""
    return 30.0 + 26.0 * math.exp(-(x / 30.0) ** 2) + 3.0 * math.sin(x / 8.0) + (5.0 if -48 < x < -34 else 0.0) - max(0.0, abs(x) - 50.0) * 0.9


def chunk(m, x0, x1, z0, z1, depth, seed, front_jit=1.3, set_back=0.0, zb=None):
    """One faceted block of the cliff: corners jittered, the front bulging in facets."""
    rr = random.Random(seed)
    pts = []
    for xi, x in enumerate((x0, x1)):
        for z in (z0 if zb is None else zb[xi], z1):
            yf = yface(x, z) + set_back + rr.uniform(-0.4, 0.6)
            pts.append((x + rr.uniform(-0.4, 0.4), yf, z + rr.uniform(-0.3, 0.3)))
            pts.append((x + rr.uniform(-0.4, 0.4), yf + depth, z))
    for _ in range(4):
        x = rr.uniform(x0 + 0.8, x1 - 0.8)
        z = rr.uniform(z0 + 0.8, z1 - 0.8)
        pts.append((x, yface(x, z) + set_back - rr.uniform(0.3, front_jit), z))
    hull(m, pts)


def moss_cap(x0, x1, z, set_back, seed, m='mech'):
    """Thin moss pad on a ledge's top, lipping over its front edge."""
    rr = random.Random(seed)
    pts = []
    for t in (0.0, 0.33, 0.66, 1.0):
        x = x0 + (x1 - x0) * t + rr.uniform(-0.3, 0.3)
        yf = yface(x, z) + set_back
        pts.append((x, yf - 0.5, z - 0.35))
        pts.append((x, yf - 0.4, z + 0.3))
        pts.append((x, yf + rr.uniform(1.2, 2.4), z + 0.3))
    hull(m, pts)


def moss_curtain(top, w, L, seed, rz=0.0, m='mech2'):
    """A ragged hanging sheet of moss: a few tapering tongues of different lengths side by side, no ropes."""
    rr = random.Random(seed)
    x, y, z = top
    n = max(2, int(w / 0.9))
    with place((x, y, z), rz=rz):
        for i in range(n):
            cx = -w / 2 + (i + 0.5) * w / n
            hw = w / n * 0.62
            l = L * rr.uniform(0.45, 1.0)
            pts = [(cx - hw, 0, 0.3), (cx + hw, 0, 0.3), (cx - hw, 0.22, 0.3), (cx + hw, 0.22, 0.3),
                   (cx - hw * 0.95, -0.05 - 0.04 * l, -l * 0.7), (cx + hw * 0.9, -0.05 - 0.04 * l, -l * 0.75),
                   (cx + rr.uniform(-0.15, 0.15), -0.1 - 0.06 * l, -l), (cx, 0.12, -l * 0.6)]
            hull(m if i % 3 else ('mech' if m == 'mech2' else 'mech2'), pts)


def boulder(c, s, seed, moss=True, m='skala2'):
    x, y, z = c
    rock(m, (x, y, z + s[2] * 0.35), s, seed, 12, flat=0.35)
    if moss:
        rr = random.Random(seed + 7)
        rock('mech' if seed % 2 else 'mech2', (x + rr.uniform(-0.2, 0.2) * s[0], y + rr.uniform(-0.2, 0.2) * s[1],
                                               z + s[2] * 1.15), (s[0] * 0.7, s[1] * 0.65, s[2] * 0.3), seed + 3, 9)


def cliff():
    global G
    # columns of the two massifs beside the mouth and the lintel band over it
    cols = []
    edges_l = [-XL, -56.0, -46.5, -37.5, -29.0, -21.5, -15.5, -MOUTH_HW - 0.6]
    edges_r = [MOUTH_HW + 0.6, 15.0, 21.0, 28.5, 37.0, 46.0, 56.5, XL]
    for e in (edges_l, edges_r):
        for i in range(len(e) - 1):
            cols.append((e[i], e[i + 1], 'skala_l' if e is edges_l else 'skala_p'))
    for i in range(4):
        cols.append((-MOUTH_HW - 0.6 + i * (2 * MOUTH_HW + 1.2) / 4, -MOUTH_HW - 0.6 + (i + 1) * (2 * MOUTH_HW + 1.2) / 4, 'skala_g'))
    k = 0
    for (x0, x1, grp) in cols:
        G = grp
        xm = (x0 + x1) / 2
        top = min(crest(x0), crest(x1), crest(xm))
        z = 0.0 if grp != 'skala_g' else max(arch(x0), arch(x1))
        sb = R.uniform(-0.4, 0.8)
        band = 0
        while z < top - 0.5:
            h = R.uniform(7.0, 10.5) if band else R.uniform(5.0, 8.0)
            zb = None
            if grp == 'skala_g' and band == 0:
                h = 6.5
                zb = (arch(x0) - 0.4, arch(x1) - 0.4)
            z1 = min(top, z + h)
            if top - z1 < 3.5:
                z1 = top
            depth = 26.0 if z1 < top else 22.0
            mat = ('skala', 'skala2', 'skala3')[(k + band) % 3]
            ja = R.uniform(-1.6, 1.2) if x0 != MOUTH_HW + 0.6 and grp != 'skala_g' else 0.0
            jb = R.uniform(-1.2, 1.6) if x1 != -MOUTH_HW - 0.6 and grp != 'skala_g' else 0.0
            chunk(mat, x0 - 0.3 + ja, x1 + 0.3 + jb, z - 0.4, z1, depth, 100 + k * 13 + band, set_back=sb, zb=zb)
            # the next band sets back or juts out a little: ledges, moss on the ledge tops
            nsb = R.uniform(-0.6, 1.8)
            if nsb - sb > 0.7 and z1 < top:
                moss_cap(x0 + 0.4, x1 - 0.4, z1, sb, 300 + k * 7 + band, 'mech' if band % 2 else 'mech2')
            sb = nsb
            z = z1
            band += 1
        # the crown: a grassy mossy top over the block
        G = 'korona'
        rr = random.Random(500 + k)
        yb = yface(xm, top) + sb
        for j in range(2):
            rock(('skala2', 'skala3')[j], (xm + rr.uniform(-3, 3), yb + 5 + j * 8, top + 0.5), (rr.uniform(3, 5), 4, rr.uniform(1.5, 3)),
                 560 + k * 2 + j, 9)
        hull('mech_z', [(x0 - 0.5, yb - 0.6, top - 0.5), (x1 + 0.5, yb - 0.6, top - 0.5), (x0 - 0.5, yb + 22, top - 0.5),
                        (x1 + 0.5, yb + 22, top - 0.5), (x0 + 1, yb + 1.5, top + rr.uniform(0.8, 1.6)),
                        (x1 - 1, yb + 2, top + rr.uniform(0.8, 1.6)), (xm, yb + 12, top + rr.uniform(1.4, 2.6)),
                        (x0 + 1, yb + 20, top + 0.8), (x1 - 1, yb + 20, top + 0.8)])
        k += 1
    # spurs and bulges of rock jutting from the face (break the blocks' straight lines)
    for i in range(34):
        x = R.uniform(-63, 63)
        if abs(x) < MOUTH_HW + 3.5:
            continue
        z = R.uniform(2, crest(x) - 4)
        G = 'skala_l' if x < 0 else 'skala_p'
        s_ = R.uniform(2.2, 5.5)
        rock(('skala', 'skala2', 'skala3', 'skala_m')[i % 4], (x, yface(x, z) - 0.2, z), (s_ * R.uniform(0.9, 1.5), s_ * 0.7, s_),
             600 + i, 10)
    # the side ends of the wings: rough buttresses stepping down into the ground
    G = 'skala_l'
    for sx, grp in ((-1, 'skala_l'), (1, 'skala_p')):
        G = grp
        x = sx * XL
        for j, (h, w, dy) in enumerate(((24, 9, -2), (14, 8, -7), (7, 7, -11))):
            rock('skala3' if j % 2 else 'skala2', (x - sx * 2 + sx * j * 2.5, yface(x) + 8 + dy, h * 0.4),
                 (w, 9, h * 0.75), 700 + j + (sx > 0) * 10, 12, flat=0.4)
    # the mouth: the lintel's brow (bumps above the clear height) and the jambs' inner faces, dark and wet
    G = 'jaskinia'
    for i in range(9):
        x = -MOUTH_HW - 0.2 + i * (2 * MOUTH_HW + 0.4) / 8
        zb = arch(x) + R.uniform(0.0, 0.6)
        rock('skala_m' if i % 2 else 'skala3', (x, yface(x, zb) + 0.6, zb + 1.9), (2.4, 2.6, 2.0), 800 + i, 9)
    # the arch's ceiling inside, segment by segment along the arch
    for i in range(8):
        xa = -MOUTH_HW - 0.6 + i * (2 * MOUTH_HW + 1.2) / 8
        xb = xa + (2 * MOUTH_HW + 1.2) / 8
        hull('skala_m', [(x, y, z) for x in (xa, xb) for y in (0.5, DEEP + 0.5) for z in (arch(x) - 0.1, arch(x) + 3)])
    for sx in (-1, 1):
        # inner side walls of the interior and the corner fillets at the jambs (outside the clear rectangle)
        hull('skala_m', [(sx * MOUTH_HW, 0.4, -0.3), (sx * MOUTH_HW, DEEP + 0.5, -0.3), (sx * MOUTH_HW, 0.4, MOUTH_H + 2),
                         (sx * MOUTH_HW, DEEP + 0.5, MOUTH_H + 2), (sx * (MOUTH_HW + 3), 0.4, -0.3),
                         (sx * (MOUTH_HW + 3), DEEP + 0.5, MOUTH_H + 3), (sx * (MOUTH_HW + 3), 0.4, MOUTH_H + 3),
                         (sx * (MOUTH_HW + 3), DEEP + 0.5, -0.3)])
        for j in range(4):
            z = 2 + j * 4.6
            rock('ciemny', (sx * (MOUTH_HW + 0.5), 2 + j * 2.4, z), (0.9, 2.2, 2.2), 820 + j + (sx > 0) * 9, 8)
        # the jambs' outer edges: rough pillars of rock framing the opening
        for j in range(3):
            z = 3 + j * 6.5
            rock('skala2' if j % 2 else 'skala', (sx * (MOUTH_HW + 1.6), yface(MOUTH_HW, z) - 0.6, z),
                 (1.6, 1.8, 3.8), 840 + j + (sx > 0) * 9, 10)
    # interior floor and the dark back
    hull('ciemny', [(-MOUTH_HW, 0.5, -0.4), (MOUTH_HW, 0.5, -0.4), (-MOUTH_HW, DEEP + 0.5, -0.4),
                    (MOUTH_HW, DEEP + 0.5, -0.4), (-MOUTH_HW, 0.5, 0.02), (MOUTH_HW, 0.5, 0.02),
                    (-MOUTH_HW, DEEP + 0.5, 0.02), (MOUTH_HW, DEEP + 0.5, 0.02)])
    # stalactites inside the mouth's ceiling (short, all above the clear height)
    for i in range(9):
        x = R.uniform(-MOUTH_HW + 1, MOUTH_HW - 1)
        y = R.uniform(2.5, DEEP - 1)
        cyl('skala_m', (x, y, arch(x) + 0.5), R.uniform(0.4, 0.8), min(arch(x) + 0.5 - MOUTH_H - 0.2, R.uniform(1.2, 3.0)), 5, 0.0, (math.pi, 0, 0))
    G = 'mrok'
    # the black veil at the end of the lit mouth: where the terrain's passage takes over (delete in game if the
    # passage is carved through the model, see WPISY)
    boxr('mrok', -MOUTH_HW - 0.6, MOUTH_HW + 0.6, DEEP, DEEP + 0.4, -0.4, arch(0) + 0.5)


# ---------------------------------------------------------------- trees on the crown and their roots
def root_path(m, pts, r0, r1, n=6):
    L = len(pts) - 1
    for i in range(L):
        ra = r0 + (r1 - r0) * i / L
        rb = r0 + (r1 - r0) * (i + 1) / L
        limb(m, pts[i], pts[i + 1], ra * 1.04, rb, n)


def face_root(x0, x_end, z_top, z_end, r0, seed, wig=2.5, ground_run=0.0, m='korzen'):
    """A root coming over the cliff's edge at (x0, z_top) and snaking down the face to (x_end, z_end)."""
    rr = random.Random(seed)
    pts = []
    yb = yface(x0, z_top)
    pts.append((x0 + rr.uniform(-1, 1), yb + 5.0, z_top + 0.8))
    pts.append((x0, yb + 0.6, z_top + 0.6))
    steps = max(3, int((z_top - z_end) / 4.0))
    for i in range(1, steps + 1):
        t = i / steps
        z = z_top + (z_end - z_top) * t
        x = x0 + (x_end - x0) * t + (math.sin(t * 6.5 + seed) + 0.5 * math.sin(t * 13 + seed * 2)) * wig * min(1.0, 3 * t)
        pts.append((x, yface(x, z) + 0.3 - r0 * (0.7 - 0.3 * t), z))
    if ground_run:
        x, y, z = pts[-1]
        pts.append((x + rr.uniform(-2, 2), y - ground_run * 0.6, 0.6))
        pts.append((x + rr.uniform(-4, 4), y - ground_run, 0.1))
    root_path(m, pts, r0, r0 * 0.3)
    # side rootlets running diagonally across the face, ending on it
    for j in (1, 2):
        i0 = min(len(pts) - 2, 1 + j * (len(pts) - 2) // 3)
        x, y, z = pts[i0]
        d = rr.choice((-1, 1))
        q = [(x, y, z)]
        for k in range(1, 4):
            zz = z - k * rr.uniform(3, 5)
            if zz < 1:
                break
            xx = x + d * k * rr.uniform(2.5, 4)
            q.append((xx, yface(xx, zz) + 0.4 - r0 * 0.3, zz))
        if len(q) > 1:
            root_path(m, q, r0 * 0.5, r0 * 0.15, 5)


def tree(x, y, z, h, s, seed):
    """Giant twisted dark tree on the crown: a gnarled leaning trunk, crooked limbs and dark canopy masses."""
    rr = random.Random(seed)
    lean = Vector((rr.uniform(-0.15, 0.15), -0.12, 1.0))
    p = Vector((x, y, z - 1.5))
    pts = [tuple(p)]
    for i in range(4):
        p = p + Vector((lean.x * h / 4 + rr.uniform(-1.4, 1.4), lean.y * h / 4 + rr.uniform(-1, 1), h / 4))
        pts.append(tuple(p))
    root_path('kora', pts, 3.4 * s, 1.5 * s, 7)
    # flare at the foot
    for k in range(5):
        a = k * 1.25 + rr.uniform(-0.2, 0.2)
        limb('kora2', (x, y, z + 3.5 * s), (x + math.cos(a) * 6 * s, y + math.sin(a) * 6 * s, z - 0.5), 1.4 * s, 0.4, 5)
    top = Vector(pts[-1])
    for k in range(5):
        a = k * 2 * math.pi / 5 + rr.uniform(-0.3, 0.3)
        base = Vector(pts[2 + k % 3])
        mid = base + Vector((math.cos(a) * 7 * s, math.sin(a) * 5 * s, 3 * s + rr.uniform(0, 2)))
        tip = mid + Vector((math.cos(a + 0.7) * 6 * s, math.sin(a + 0.7) * 4.5 * s, rr.uniform(0.5, 3)))
        limb('kora', base, mid, 1.2 * s, 0.75 * s, 5)
        limb('kora', mid, tip, 0.75 * s, 0.25 * s, 5)
        G_old = None
        blob(('igly', 'igly2', 'igly3')[k % 3], tuple(tip + Vector((0, 0, 1.5 * s))),
             (rr.uniform(6.5, 8.5) * s, rr.uniform(5.5, 7) * s, rr.uniform(2.8, 3.8) * s), seed + k, 12)
    blob('igly2', tuple(top + Vector((0, 0, 2.5 * s))), (10 * s, 8.5 * s, 4.5 * s), seed + 9, 14)
    blob('igly3', tuple(top + Vector((rr.uniform(-2, 2), 2, 7 * s))), (5.5 * s, 5 * s, 3.5 * s), seed + 11, 12)


def trees_and_roots():
    global G
    G = 'drzewa'
    T = [(-30.0, 6.0, 1.0, 17.0, 1.05, 41), (5.0, 6.5, 1.0, 20.0, 1.25, 42), (37.0, 5.5, 1.0, 16.0, 1.0, 43)]
    for (x, dy, _, h, s, seed) in T:
        z = crest(x)
        tree(x, yface(x, z) + dy, z, h, s, seed)
    G = 'korzenie'
    # the two great roots framing the mouth (from the middle tree), down to the ground beside the jambs
    face_root(-4.0, -15.0, crest(0) - 0.5, 0.5, 2.3, 61, 1.5, ground_run=5.0)
    face_root(9.0, 15.5, crest(6) - 0.5, 0.5, 2.1, 62, 1.5, ground_run=4.0)
    # the other roots over the face
    G = 'korzenie2'
    for (x0, x1, zt, ze, r, seed, gr) in ((-34, -40, crest(-34), 0.8, 1.9, 71, 6), (-26, -22, crest(-26), 6.0, 1.4, 72, 0),
                                          (-37, -52, crest(-37), 12.0, 1.2, 73, 0), (2, -4, crest(2), 26.0, 1.0, 74, 0),
                                          (12, 26, crest(12), 2.0, 1.6, 75, 5), (35, 34, crest(35), 0.8, 1.8, 76, 7),
                                          (42, 52, crest(42), 9.0, 1.3, 77, 0), (31, 22, crest(31), 18.0, 1.0, 78, 0)):
        face_root(x0, x1, zt, ze, r * 0.85, seed, 4.5, ground_run=gr, m='korzen' if seed % 2 else 'kora')


# ---------------------------------------------------------------- moss curtains, water
def curtains():
    global G
    G = 'mech'
    # over the mouth: short ones (they end above 14, the mouth stays clear), longer at the jambs
    for i, x in enumerate((-12.5, -8.5, -5.0, -1.5, 2.5, 6.0, 9.0, 12.5)):
        zt = (arch(x) + 1.5) if abs(x) < 10 else MOUTH_H + 4.0
        L = min(zt - 14.5, 8.0) if abs(x) < 10 else 11.0
        moss_curtain((x, yface(x, zt) - 1.2, zt), R.uniform(2.0, 3.2), L, 900 + i)
    # from the great roots and the ledges along the face
    for i, (x, z, w, L) in enumerate(((-22, 30, 4, 10), (-30, 18, 3, 8), (-44, 26, 3.5, 11), (-55, 16, 3, 7),
                                      (-18, 44, 4, 9), (16, 30, 3.5, 9), (24, 42, 3, 10), (30, 22, 3, 7),
                                      (47, 20, 4, 9), (55, 12, 3, 6), (-8, 40, 3, 8), (8, 47, 3.5, 7))):
        moss_curtain((x, yface(x, z) - 2.2, z), w, L, 920 + i)
    # moss patches on the face (flat cushions)
    for i in range(26):
        x = R.uniform(-62, 62)
        if abs(x) < 13:
            continue
        z = R.uniform(1.5, crest(x) - 6)
        rock(('mech', 'mech2', 'mech3')[i % 3], (x, yface(x, z) - 0.9, z), (R.uniform(1.5, 3), 0.7, R.uniform(1, 2)),
             1000 + i, 8)


CASC_X = 29.0


def water():
    global G
    G = 'woda'
    # the stream out of the cave: from inside the mouth over the forecourt, meandering south
    pts = []
    for i in range(22):
        y = DEEP - 1 - i * 4.0
        x = 3.5 + 5.5 * math.sin((y - 6) / 13.0) - (0 if y > -10 else (y + 10) * 0.12)
        w = 2.6 + min(1.6, max(0, -y) * 0.03)
        pts.append((x, y, w))
    A = [(x - w / 2, y, 0.12) for x, y, w in pts]
    B = [(x + w / 2, y, 0.12) for x, y, w in pts]
    strip('woda', A, B, closed=False)
    # banks: pebbles and flat stones along both sides
    for i, (x, y, w) in enumerate(pts):
        for sx in (-1, 1):
            if R.random() < 0.75:
                rock('kamyk' if (i + sx) % 3 else 'zwir2', (x + sx * (w / 2 + R.uniform(0.2, 0.8)), y + R.uniform(-1.5, 1.5), 0.05),
                     (R.uniform(0.5, 1.1), R.uniform(0.4, 0.9), R.uniform(0.25, 0.5)), 1100 + i * 2 + (sx > 0), 7)
    # stepping stones across the stream on the approach
    for k, (dx, y) in enumerate(((-1.2, -40.0), (0.4, -41.2), (1.8, -40.2))):
        xs = 3.5 + 5.5 * math.sin((y - 6) / 13.0) - (y + 10) * 0.12 + dx
        cyl('zwir2', (xs, y, -0.1), R.uniform(0.75, 0.95), 0.5, 6, 0.6)
    # the thin cascade down the east face into its pool, and the runnel to the stream
    G = 'woda'
    top = crest(CASC_X) - 0.5
    segs = 9
    for i in range(segs):
        z0 = top - i * top / segs
        z1 = top - (i + 1) * top / segs
        y0 = yface(CASC_X, z0) - 0.9
        y1 = yface(CASC_X, z1) - 0.9
        w0, w1 = 1.6 + i * 0.12, 1.6 + (i + 1) * 0.12
        hull('woda_j', [(CASC_X - w0 / 2, y0, z0), (CASC_X + w0 / 2, y0, z0), (CASC_X - w1 / 2, y1, z1),
                        (CASC_X + w1 / 2, y1, z1), (CASC_X, y0 + 0.35, z0), (CASC_X, y1 + 0.35, z1)])
    py = yface(CASC_X) - 3.2
    n = 12
    ring = [(CASC_X + 4.6 * math.cos(2 * math.pi * i / n) * R.uniform(0.9, 1.1),
             py + 3.4 * math.sin(2 * math.pi * i / n) * R.uniform(0.9, 1.1), 0.14) for i in range(n)]
    hull('woda', ring + [(CASC_X, py, 0.1)])
    for i, (x, y, _) in enumerate(ring):
        if i in (8, 9):
            continue
        rock('skala2' if i % 2 else 'kamyk', (x, y, 0.1), (1.1, 0.9, 0.7), 1200 + i, 8)
    # foam at the cascade's foot
    blob('kropla', (CASC_X, py + 1.6, 0.4), (1.8, 0.9, 0.35), 1250, 10)
    # runnel from the pool west to the stream
    rp = [(CASC_X - 3.5, py - 2.0), (22, py - 5), (16, py - 8), (10.8, py - 10.5)]
    A = [(x, y - 0.7, 0.13) for x, y in rp]
    B = [(x, y + 0.7, 0.13) for x, y in rp]
    strip('woda', A, B, closed=False)
    # drops falling from the lintel and dripping on the face, little splash rings below
    G = 'krople'
    for i in range(14):
        x = R.uniform(-MOUTH_HW + 1.5, MOUTH_HW - 1.5) if i < 9 else R.choice((-1, 1)) * R.uniform(12, 18)
        z = R.uniform(MOUTH_H - 3.5, MOUTH_H - 0.5) if i < 9 else R.uniform(6, 16)
        y = R.uniform(0.3, 3.0) if i < 9 else yface(x, z) - 1.2
        cyl('kropla', (x, y, z), 0.13, 0.8, 4, 0.0, (math.pi, 0, 0))
        cyl('kropla', (x, y, z), 0.13, 0.18, 4, 0.0)
    for i in range(6):
        x = R.uniform(-7, 7)
        cyl('kropla', (x, R.uniform(0.5, 3), 0.02), 0.6, 0.06, 6, 0.75)


# ---------------------------------------------------------------- glowing mushrooms and crystals
def mushroom(c, h, r, m='grzyb_g', tilt=(0, 0)):
    x, y, z = c
    top = Vector((x + tilt[0] * h, y + tilt[1] * h, z + h))
    limb('grzyb_n', (x, y, z - 0.2), top, r * 0.28, r * 0.22, 5)
    cyl('grzyb_s', tuple(top + Vector((0, 0, -0.1 * r))), r * 1.0, 0.2 * r, 7, r * 0.95)   # gills (dark underside)
    cyl(m, tuple(top + Vector((0, 0, 0.1 * r))), r, 0.55 * r, 7, 0.0)
    # pale spots on the big ones
    if r > 1.6:
        for k in range(4):
            a = k * 1.6
            box('grzyb_n', tuple(top + Vector((math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, 0.36 * r))),
                (0.35 * r * 0.4, 0.35 * r * 0.4, 0.12), (0.3, 0.2, a))


def shroom_cluster(c, n, s, seed, m='grzyb_g'):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0, 1.6) * s
        h = rr.uniform(0.6, 1.8) * s
        mushroom((x + math.cos(a) * d, y + math.sin(a) * d, z), h, rr.uniform(0.35, 0.7) * s,
                 m if k % 3 else ('grzyb_g2' if m == 'grzyb_g' else 'grzyb_g'), (rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15)))
    LIGHTS.append(((x, y, z + 1.5 * s), 90 * s, (0.35, 1.0, 0.85)))


def crystal_cluster(c, s, seed, m='krysztal'):
    rr = random.Random(seed)
    x, y, z = c
    rock('krysztal_p', (x, y, z + 0.2 * s), (1.6 * s, 1.4 * s, 0.6 * s), seed, 8)
    for k in range(rr.randint(4, 6)):
        h = rr.uniform(1.4, 4.0) * s
        r = rr.uniform(0.3, 0.6) * s
        rot = (rr.uniform(-0.45, 0.45), rr.uniform(-0.45, 0.45), rr.uniform(0, 1))
        cx, cy = x + rr.uniform(-0.8, 0.8) * s, y + rr.uniform(-0.8, 0.8) * s
        cyl(m if k % 2 else ('krysztal2' if m == 'krysztal' else 'krysztal'), (cx, cy, z - 0.2), r, h, 6, r * 0.9, rot)
        M = mtx((cx, cy, z - 0.2), rot)
        hull(m, [((r * 0.9) * math.cos(2 * math.pi * i / 6), (r * 0.9) * math.sin(2 * math.pi * i / 6), h) for i in range(6)]
             + [(0, 0, h + r * 1.6)], M)
    LIGHTS.append(((x, y - 1, z + 2.5 * s), 120 * s, (0.45, 0.85, 1.0)))


def glow():
    global G
    G = 'grzyby'
    # the two giant mushrooms flanking the mouth (outside the clear opening)
    for sx, h, r, m in ((-1, 7.5, 3.4, 'grzyb_g'), (1, 6.2, 2.9, 'grzyb_g2')):
        x = sx * (MOUTH_HW + 5.5)
        y = yface(x) - 3.0
        mushroom((x, y, 0), h, r, m, (sx * 0.12, -0.08))
        mushroom((x + sx * 2.6, y - 2.2, 0), h * 0.55, r * 0.5, 'grzyb_g2' if m == 'grzyb_g' else 'grzyb_g', (sx * 0.2, -0.1))
        mushroom((x - sx * 1.8, y - 2.8, 0), h * 0.35, r * 0.35, m, (-sx * 0.1, -0.2))
        LIGHTS.append(((x, y - 2.5, h - 1.5), 420, (0.3, 1.0, 0.85) if m == 'grzyb_g' else (0.4, 0.8, 1.0)))
    for k, (x, y, z, n, s) in enumerate(((-14, -6, 0, 6, 1.0), (16, -5, 0, 5, 0.9), (-9.5, 4, 0, 4, 0.7),
                                         (9.5, 6, 0, 4, 0.7), (-24, -1.5, 3.2, 5, 0.9), (22, 0.5, 4.5, 4, 0.8),
                                         (-36, -3, 0, 5, 1.0), (33, -12, 0, 4, 0.9), (-6, 9.5, 0, 3, 0.6),
                                         (-50, -14, 5.2, 4, 0.8), (47, -8, 0, 5, 0.9), (-20, -30, 0, 4, 0.8),
                                         (24, -36, 0, 4, 0.8))):
        shroom_cluster((x, y, z), n, s, 1300 + k, 'grzyb_g' if k % 2 else 'grzyb_g2')
    # shelf fungi on the roots and the face
    for k in range(14):
        x = R.choice((-1, 1)) * R.uniform(12, 40)
        z = R.uniform(4, 26)
        y = yface(x, z) - 1.4
        cyl('grzyb_g' if k % 2 else 'grzyb_g2', (x, y, z), R.uniform(0.7, 1.3), 0.3, 6, 0.4, (0.15, 0, 0))
    G = 'krysztaly'
    for k, (x, y, z, s) in enumerate(((-12.2, -1.5, 0, 1.3), (12.5, -2.5, 0, 1.1), (-11.2, 8.5, 0, 0.8),
                                      (11.0, 3.0, 0, 0.9), (-19, -3.5, 0, 1.0), (19.5, -2.0, 0, 0.9),
                                      (-15.5, 2.5, 7.0, 0.8), (15.0, 1.5, 11.0, 0.7), (6.5, 11.0, 0, 0.7))):
        crystal_cluster((x, y, z), s, 1400 + k)


# ---------------------------------------------------------------- forecourt: shelves, boulders, scree, trunks
def slab(m, c, rx, ry, h, seed, side=0.85, bottom=-0.6):
    """An irregular rock slab with a near-flat top at h and rough sloping sides."""
    rr = random.Random(seed)
    pts = []
    n = 11
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.25, 0.25)) / n
        k = rr.uniform(0.8, 1.1)
        pts.append((c[0] + rx * k * math.cos(a), c[1] + ry * k * math.sin(a), bottom))
        kt = k * side * rr.uniform(0.92, 1.0) if side < 0.5 else k * rr.uniform(0.78, 0.9)
        if side < 0.5:
            kt = k
        pts.append((c[0] + rx * kt * math.cos(a), c[1] + ry * kt * math.sin(a), h + rr.uniform(-0.25, 0.25)))
    hull(m, pts)

def forecourt():
    global G
    G = 'teren'
    # west rock shelf (tops 5 and 3.5) of overlapping slabs, a gravel ramp down east to the forecourt
    for i, (x, y, rx, ry, h, m) in enumerate(((-54, -6, 11, 11, 5.0, 'skala3'), (-46, -20, 12, 11, 5.2, 'skala'),
                                              (-40, -34, 10, 8, 4.6, 'skala3'), (-58, -24, 7, 9, 3.6, 'skala2'),
                                              (-36, -10, 8, 7, 4.8, 'skala2'), (-50, -42, 8, 6, 3.2, 'skala'))):
        slab(m, (x, y), rx, ry, h, 1500 + i)
    for i, (x, y, rx, ry) in enumerate(((-48, -14, 8, 6), (-42, -28, 6, 5), (-55, -4, 5, 5))):
        slab('mech_z', (x, y), rx, ry, 5.55, 1510 + i, side=0.25, bottom=4.6)
    hull('zwir', [(-31, -40, -0.3), (-29, -22, -0.3), (-34, -14, -0.3), (-36, -16, 4.6), (-35, -32, 4.4),
                  (-19, -36, -0.3), (-18, -24, -0.3), (-21, -16, -0.3)])
    for i, (x, y, s) in enumerate(((-29, -41, 2.4), (-25, -18, 1.6), (-40, -46, 2.6), (-50, -50, 2.0))):
        rock('skala2', (x, y, 0.8), (s * 1.4, s, s * 1.2), 1520 + i, 10, flat=0.3)
    # east stepped knoll (terraces 3 and 6) with a rough ramp from the west
    for i, (x, y, rx, ry, h, m) in enumerate(((46, -36, 15, 13, 3.0, 'skala3'), (56, -24, 8, 8, 2.6, 'skala2'),
                                              (52, -40, 8, 8, 6.2, 'skala'), (44, -48, 7, 6, 5.0, 'skala2'))):
        slab(m, (x, y), rx, ry, h, 1530 + i)
    slab('mech_z', (52, -40), 5.5, 5.5, 6.65, 1540, side=0.2, bottom=5.8)
    hull('zwir', [(30, -42, -0.3), (32, -28, -0.3), (22, -30, -0.3), (22, -40, -0.3), (33, -38, 2.8), (34, -30, 2.8)])
    # scree along the foot of the cliff
    G = 'piarg'
    for i in range(70):
        x = R.uniform(-64, 64)
        if abs(x) < 12.5 or abs(x - CASC_X) < 6:
            continue
        y = yface(x) - R.uniform(0.5, 7.0)
        s = R.uniform(0.6, 2.2) * (1.4 if R.random() < 0.15 else 1.0)
        rock(('zwir', 'zwir2', 'skala2', 'kamyk')[i % 4], (x, y, s * 0.25), (s * 1.2, s, s * 0.8), 1600 + i, 7)
    # flat outcrops in the forecourt (low, walkable)
    for i, (x, y, w, d) in enumerate(((-14, -22, 7, 5), (14, -16, 6, 4), (-6, -50, 8, 5), (28, -58, 6, 4),
                                       (-22, -58, 6, 5), (10, -30, 5, 3.5))):
        rock('skala3' if i % 2 else 'zwir', (x, y, 0.0), (w, d, 0.55), 1700 + i, 10, flat=0.0)
    G = 'glazy'
    for i, (x, y, s) in enumerate(((-24, -12, 3.6), (25, -8, 3.2), (-46, -52, 4.2), (60, -6, 4.0), (-60, -30, 3.0),
                                   (40, -62, 3.4), (-10, -66, 2.6), (18, -48, 2.4), (-36, -60, 2.8), (6, -62, 2.0),
                                   (-58, 12, 3.4), (62, 6, 3.0), (-17, -4, 2.2), (19, -1, 1.8))):
        boulder((x, y, 0.0 if not (-62 < x < -30 and -40 < y < 0) else 5.0),
                (s * R.uniform(1.0, 1.4), s, s * R.uniform(0.8, 1.2)), 1800 + i, moss=i % 4 != 3)


def fallen_trunk(c, rz, L, r, seed, plate=True, broken=True):
    rr = random.Random(seed)
    with place(c, rz=rz):
        pts = [(-L / 2, 0, r * 0.85)]
        for i in range(1, 4):
            pts.append((-L / 2 + L * i / 3, rr.uniform(-0.6, 0.6), r * 0.85 + rr.uniform(-0.15, 0.2)))
        root_path('kora', pts, r, r * 0.78, 7)
        # moss along the top
        for i in range(3):
            x = -L / 2 + L * (i + 0.5) / 3
            blob('mech' if i % 2 else 'mech2', (x, pts[i][1] * 0.5, r * 1.6), (L / 6.5, r * 0.6, r * 0.35), seed + i, 9)
        # broken end: jagged splinters
        if broken:
            ex = L / 2
            for k in range(5):
                a = k * 1.25
                limb('drzazga', (ex - 0.3, pts[-1][1] + math.cos(a) * r * 0.5, r * 0.85 + math.sin(a) * r * 0.5),
                     (ex + rr.uniform(0.8, 2.2), pts[-1][1] + math.cos(a) * r * 0.4, r * 0.85 + math.sin(a) * r * 0.4),
                     0.3 * r, 0.02, 4)
        if plate:
            # the root plate standing up at the foot, earth and stones in it
            hull('kora2', [(-L / 2 - 0.4, math.cos(a) * r * 2.6, r * 0.85 + math.sin(a) * r * 2.4) for a in
                           [i * 2 * math.pi / 9 for i in range(9)]] +
                 [(-L / 2 - 1.4, math.cos(a) * r * 2.3, r * 0.85 + math.sin(a) * r * 2.1) for a in
                  [i * 2 * math.pi / 9 for i in range(9)]])
            for k in range(7):
                a = k * 0.9 + 0.3
                limb('korzen', (-L / 2 - 1.0, math.cos(a) * r * 2.0, r * 0.85 + math.sin(a) * r * 2.0),
                     (-L / 2 - rr.uniform(2.5, 4.5), math.cos(a) * r * 3.4, max(0.2, r * 0.85 + math.sin(a) * r * 3.0)),
                     0.35 * r, 0.08, 4)


def trunks():
    global G
    G = 'pnie'
    fallen_trunk((-30.0, -24.0, 0.0), 0.5, 22, 1.5, 1900)     # down the shelf's ramp (it rests on the shelf's edge)
    fallen_trunk((36.0, -10.0, 0.0), 2.7, 18, 1.3, 1910, plate=False)
    fallen_trunk((-34.0, -66.0, 0.0), 0.3, 20, 1.4, 1920)
    # stumps
    for i, (x, y, r) in enumerate(((-52, -22, 1.6), (50, -60, 1.4), (-40, 4, 1.3))):
        z0 = 5.0 if (-62 < x < -30 and -40 < y < 0) else 0.0
        cyl('kora', (x, y, z0 - 0.3), r, 2.4, 7, r * 0.85)
        cyl('drzazga', (x, y, z0 + 2.1), r * 0.85, 0.3, 7, r * 0.6)
        for k in range(4):
            a = k * 1.57 + 0.4
            limb('kora2', (x, y, z0 + 0.8), (x + math.cos(a) * r * 2.4, y + math.sin(a) * r * 2.4, z0 - 0.2), 0.55 * r, 0.1, 4)


# ---------------------------------------------------------------- barricades, bones, webs
def stake(base, h, r, lean, seed, m='drewno'):
    x, y, z = base
    rr = random.Random(seed)
    top = Vector((x + lean[0] * h, y + lean[1] * h, z + h))
    limb(m, (x, y, z - 0.4), top, r, r * 0.9, 5)
    if rr.random() < 0.55:
        # sharpened point
        d = (top - Vector((x, y, z))).normalized()
        limb(m, tuple(top), tuple(top + d * r * 2.4), r * 0.9, 0.0, 5)
    else:
        # snapped: splinters
        for k in range(3):
            a = k * 2.1 + rr.uniform(0, 1)
            limb('drzazga', tuple(top - Vector((0, 0, 0.1))), tuple(top + Vector((math.cos(a) * r * 0.5, math.sin(a) * r * 0.5,
                                                                              rr.uniform(0.4, 1.0)))), r * 0.35, 0.0, 4)


def plank(c, L, w, rz, tilt=0.0, m='deski'):
    with place(c, rz=rz, ry=tilt):
        boxr(m, -L / 2, L / 2, -w / 2, w / 2, 0, 0.22)


def barricades():
    global G
    G = 'barykady'
    # the old palisade that once closed the mouth: torn apart, only its ends stand beside the jambs
    for sx in (-1, 1):
        x0 = sx * (MOUTH_HW + 1.0)
        for k in range(6):
            x = x0 + sx * k * 0.95
            y = yface(x) - 4.2 - k * 0.25
            h = (5.5, 7.0, 4.2, 6.4, 3.0, 5.0)[k] * (0.9 if sx > 0 else 1.0)
            stake((x, y, 0), h, 0.42, (sx * 0.05 * (k % 3), -0.18 - 0.04 * k), 2000 + k + (sx > 0) * 10)
        # a low rail behind the stakes (ends at the end stakes, no cross)
        xa, xb = x0 + sx * 0.4, x0 + sx * 4.4
        beam('belki', (xa, yface(xa) - 3.4, 2.4), (xb, yface(xb) - 3.3, 1.9), 0.35, 0.45)
    # the torn sections lying flat in the forecourt, stakes and planks scattered (none crossing another)
    for k, (x, y, rz, L) in enumerate(((-7.5, -9.0, 0.35, 6.5), (-3.0, -13.0, -0.25, 5.5), (6.5, -11.5, 1.3, 6.0),
                                       (10.5, -7.0, 0.9, 5.0), (-12.0, -14.5, 1.8, 4.5), (1.5, -18.5, 0.1, 4.0))):
        with place((x, y, 0.0), rz=rz):
            limb('drewno', (-L / 2, 0, 0.42), (L / 2, 0, 0.42), 0.42, 0.38, 5)
            limb('drewno', (L / 2, 0, 0.42), (L / 2 + 0.9, 0, 0.42), 0.38, 0.0, 5)
    # a fallen palisade section: stakes side by side with the binding rails, lying on its face
    with place((-16.0, -9.0, 0.0), rz=-0.4):
        for k in range(5):
            limb('drewno', (k * 0.9, -2.8, 0.42), (k * 0.9 + 0.1, 2.8, 0.42), 0.42, 0.38, 5)
            limb('drewno', (k * 0.9 + 0.1, 2.8, 0.42), (k * 0.9 + 0.1, 3.8, 0.42), 0.38, 0.0, 5)
        boxr('belki', -0.4, 4.2, -1.6, -1.1, 0.75, 1.1)
    with place((15.0, -10.5, 0.0), rz=0.5):
        for k in range(4):
            limb('drewno', (k * 0.9, -2.4, 0.42), (k * 0.9 - 0.15, 2.4 - (k % 2) * 1.2, 0.42), 0.42, 0.36, 5)
        boxr('belki', -0.4, 3.2, 0.8, 1.3, 0.75, 1.1)
    # loose planks and a broken door of boards
    for k, (x, y, rz, L, t) in enumerate(((-4.0, -5.0, 0.6, 3.2, 0.0), (4.5, -4.5, -0.9, 2.6, 0.0),
                                          (-9.0, -19.0, 2.2, 3.0, 0.0), (8.0, -17.5, 0.2, 2.8, 0.0),
                                          (13.5, -15.0, 1.9, 3.4, 0.0))):
        plank((x, y, 0.0), L, 0.9, rz)
    with place((-20.5, -6.0, 0.0), rz=0.25, rx=-1.25):
        for k in range(4):
            boxr('deski', -2.0 + k * 1.0, -1.1 + k * 1.0, -0.1, 0.1, 0, 4.8 - (k % 2) * 0.9)
        boxr('belki', -2.1, 2.0, 0.1, 0.35, 0.8, 1.3)
        boxr('belki', -2.1, 2.0, 0.1, 0.35, 3.3, 3.8)
    # an old hunters' lantern left on a boulder by the west jamb (the only warm light)
    lantern((-17.0, -4.0, 4.4), 0.9)


def small_skull(c, s, rz, seed):
    """A small animal's skull (fox or hare size): bleached, no blood."""
    with place(c, rz=rz):
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in ((-0.4, -0.3, 0), (0.4, -0.3, 0), (-0.45, 0.4, 0), (0.45, 0.4, 0),
                                                            (-0.35, -0.2, 0.55), (0.35, -0.2, 0.55), (-0.3, 0.4, 0.5),
                                                            (0.3, 0.4, 0.5), (-0.15, -1.1, 0.05), (0.15, -1.1, 0.05),
                                                            (-0.1, -1.05, 0.25), (0.1, -1.05, 0.25))])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.26 * s, -0.36 * s, 0.33 * s), (0.2 * s, 0.1 * s, 0.18 * s), (0.2, 0, sx * 0.4))


def bone_pile(c, n, seed):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = rr.uniform(0, 6.28)
        L = rr.uniform(0.7, 1.6)
        px, py = x + rr.uniform(-1.6, 1.6), y + rr.uniform(-1.6, 1.6)
        limb('kosc' if k % 2 else 'kosc2', (px, py, z + 0.12), (px + math.cos(a) * L, py + math.sin(a) * L, z + 0.12),
             0.11, 0.09, 4)
    for k in range(2):
        small_skull((x + rr.uniform(-1.2, 1.2), y + rr.uniform(-1.2, 1.2), z), rr.uniform(0.45, 0.7), rr.uniform(0, 6.28), seed + k)
    # a little ribcage
    rx, ry = x + rr.uniform(-1, 1), y + rr.uniform(-1, 1)
    rz = rr.uniform(0, 6.28)
    with place((rx, ry, z), rz=rz):
        limb('kosc2', (-1.0, 0, 0.15), (1.0, 0, 0.18), 0.1, 0.08, 4)
        for k in range(5):
            xx = -0.8 + k * 0.4
            for sy in (-1, 1):
                limb('kosc', (xx, 0, 0.18), (xx + 0.15, sy * 0.55, 0.45), 0.06, 0.05, 4)
                limb('kosc', (xx + 0.15, sy * 0.55, 0.45), (xx + 0.25, sy * 0.75, 0.05), 0.05, 0.04, 4)


def bones():
    global G
    G = 'kosci'
    for k, (x, y, z, n) in enumerate(((-7.0, 5.0, 0, 6), (7.5, 9.0, 0, 5), (-15.0, -12.0, 0, 5), (18.5, -4.0, 0, 4),
                                      (-30.0, 0.5, 0, 4), (40.0, -18.0, 3.0, 4), (-44.0, -30.0, 5.0, 5), (2.0, -26.0, 0, 3))):
        bone_pile((x, y, z), n, 2100 + k)


def web(center, R0, n, seed, rot, anchors=None):
    """A spider web: irregular spokes (7-9, never 4) and three loose rings of thread between them."""
    rr = random.Random(seed)
    M = mtx(center, rot)
    spokes = []
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.2, 0.2)) / n + 0.2
        L = R0 * rr.uniform(0.75, 1.15)
        spokes.append((a, L))
    for a, L in spokes:
        beam('siec', M @ Vector((0, 0, 0)), M @ Vector((math.cos(a) * L, 0, math.sin(a) * L)), 0.07)
    for ring in (0.3, 0.55, 0.8):
        for i in range(n):
            a0, L0 = spokes[i]
            a1, L1 = spokes[(i + 1) % n]
            p0 = M @ Vector((math.cos(a0) * L0 * ring, 0, math.sin(a0) * L0 * ring))
            p1 = M @ Vector((math.cos(a1) * L1 * ring, 0, math.sin(a1) * L1 * ring))
            beam('siec', p0, p1, 0.05)
    hull('siec', [tuple(M @ Vector((math.cos(a) * 0.25, 0, math.sin(a) * 0.25))) for a, _ in spokes[:6]])


def webs():
    global G
    G = 'pajeczyny'
    # in the upper corners of the mouth (outside the clear opening, against the jambs and the brow)
    for sx in (-1, 1):
        x = sx * (MOUTH_HW + 2.6)
        web((x, yface(x, 16) - 2.6, 17.0), 3.8, 8, 2200 + (sx > 0), (0, 0, sx * 0.25))
    # between boulders and on the face
    for k, (x, y, z, r, rz) in enumerate(((-21.5, -10.0, 3.2, 2.6, 0.9), (22.5, -5.5, 2.8, 2.3, -0.6),
                                          (-44.0, -48.0, 3.4, 2.8, 0.4), (-26.0, 8.0, 10.0, 3.4, 0.0),
                                          (40.0, 4.0, 8.0, 3.0, -0.1), (-56.0, -8.0, 4.0, 2.4, 1.2),
                                          (57.0, -3.0, 3.4, 2.6, -1.0))):
        web((x, y, z), r, 7 + k % 3, 2210 + k, (0, 0, rz))
    # egg sacs on the stones (on the ground and the rock, not hanging)
    for k, (x, y, z) in enumerate(((-22.5, -8.5, 0.4), (-20.0, -11.5, 0.3), (23.5, -3.5, 0.3), (-45.0, -46.0, 0.3),
                                   (-27.0, 3.0, 0.3), (41.5, 1.0, 0.4), (-12.5, 1.5, 0.3), (13.5, 0.5, 0.3))):
        for j in range(3):
            blob('kokon', (x + j * 0.7, y + (j % 2) * 0.6, z + 0.35), (0.55, 0.45, 0.4), 2300 + k * 3 + j, 9)


def build_scene():
    cliff()
    trees_and_roots()
    curtains()
    water()
    glow()
    forecourt()
    trunks()
    barricades()
    bones()
    webs()


# ---------------------------------------------------------------- render-only context
FIGS = [(-3.0, -15.0, 0.2), (14.0, -44.0, 2.6)]


def pine(x, y, z, h, seed):
    rr = random.Random(seed)
    limb('c_trunk', (x, y, z - 0.5), (x, y, z + h * 0.35), h * 0.04, h * 0.03, 5)
    for k in range(4):
        r = h * (0.28 - k * 0.055)
        cyl('c_pine' if (k + seed) % 2 else 'c_pine2', (x, y, z + h * (0.18 + k * 0.19)), r, h * 0.3, 6, 0.0,
            (0, 0, rr.uniform(0, 1)))


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    # forest floor: a big plane falling gently away to the south, a lighter path to the mouth
    boxr('c_ground', -700, 700, -700, 300, -2.0, -0.12)
    for k in range(40):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(90, 300)
        x, y = math.cos(a) * d, math.sin(a) * d - 40
        if y > 10:
            continue
        rock('c_ground2' if k % 2 else 'c_ground', (x, y, -1.0), (rr.uniform(20, 40), rr.uniform(15, 30), rr.uniform(2.5, 6)), 3500 + k, 10, flat=0.2)
    path = []
    for i in range(14):
        y = -14 - i * 8
        x = 4 + 5.5 * math.sin((y - 6) / 13.0) + (y + 10) * 0.12 - 9 - i * 0.6
        path.append((x, y))
    strip('c_path', [(x - 3.2, y, -0.08) for x, y in path], [(x + 3.2, y, -0.08) for x, y in path], closed=False)
    # the rock continuing behind and beside the model (the map's rim)
    for k in range(12):
        x = -150 + k * 27 + rr.uniform(-6, 6)
        if abs(x) < 70:
            y = 40 + rr.uniform(0, 20)
            h = rr.uniform(48, 66)
        else:
            y = yface(min(abs(x), 66) * (1 if x > 0 else -1)) + 6 + rr.uniform(0, 14)
            h = rr.uniform(26, 44)
        rock('c_rock', (x, y, h * 0.4), (rr.uniform(14, 20), 16, h * 0.7), 3000 + k, 12, flat=0.5)
    # dark pines round the forecourt (not in the open middle) and on the crown behind the trees
    k = 0
    while k < 70:
        x = rr.uniform(-170, 170)
        y = rr.uniform(-170, -10)
        if abs(x) < 75 and y > -95:
            continue
        pine(x, y, -0.6, rr.uniform(22, 38), 3100 + k)
        k += 1
    for k in range(26):
        x = rr.uniform(-120, 120)
        y = rr.uniform(30, 80)
        if abs(x) < 70:
            z = crest(x) - 2 if abs(x) < 66 else 30
        else:
            z = 34
        pine(x, y + 6, z, rr.uniform(18, 30), 3200 + k)
    # the plateau behind the cliff (the forest goes on up there) and the stream running on south
    boxr('c_plateau', -700, 700, 22, 700, -2.0, 15.0)
    for k in range(120):
        x = rr.uniform(-300, 300)
        y = rr.uniform(32, 320)
        pine(x, y, 14.5, rr.uniform(22, 40), 3600 + k)
    pts = []
    for i in range(30):
        y = -77 - i * 6.0
        pts.append((3.5 + 5.5 * math.sin((y - 6) / 13.0) - (y + 10) * 0.12 + 10 * math.sin(i / 6.0), y))
    strip('woda', [(x - 2.4, y, -0.02) for x, y in pts], [(x + 2.4, y, -0.02) for x, y in pts], closed=False)
    # far ridges
    for k in range(10):
        x = -900 + k * 200 + rr.uniform(-50, 50)
        cyl('c_far' if k % 2 else 'c_far2', (x, 700 + rr.uniform(-80, 80), -5), rr.uniform(160, 240),
            rr.uniform(120, 220), 6, 0.0, (0, 0, rr.uniform(0, 3)))
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, 0), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


def mist_material(strength=0.35, mix=0.2, col='#7F8CA8', name='c_mist'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin(col), 1)
    em.inputs['Strength'].default_value = strength
    mx = nt.nodes.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = mix
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs['Surface'])
    return m


def mist(coll):
    mm = mist_material()
    for k, (y, z) in enumerate(((-95, 3.0), (-140, 5.0), (-60, 1.6))):
        me = bpy.data.meshes.new('c_mist%d' % k)
        b = bmesh.new()
        vs = [b.verts.new(p) for p in ((-260, y, z), (260, y, z), (260, y + 30, z), (-260, y + 30, z))]
        b.faces.new(vs)
        b.to_mesh(me)
        b.free()
        me.materials.append(mm)
        o = bpy.data.objects.new('c_mist%d' % k, me)
        coll.objects.link(o)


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
    stops = [(0.0, '#B07A62'), (0.05, '#7E6470'), (0.16, '#4A4A66'), (0.4, '#262844'), (1.0, '#121426')]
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
    sc.view_settings.exposure = float(arg('--exposure', '0.65'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.64, 0.45)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(64), 0, math.radians(-128)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.0
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(50), 0, math.radians(20)), 'XYZ')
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
        ((-92.0, -118.0, 42.0), (2.0, -4.0, 22.0), 24, 'PERSP'),      # (1) hero 3/4 from the south-west
        ((70.0, -132.0, 96.0), (-2.0, -18.0, 12.0), 24, 'PERSP'),     # (2) 3/4 game camera
        ((-16.0, -36.0, 9.0), (2.0, 2.0, 9.0), 22, 'PERSP'),          # (3) the mouth close up
        ((-10.0, -96.0, 5.4), (1.0, 0.0, 14.0), 24, 'PERSP'),         # (4) player eye on the approach path
        ((0.0, -20.0, 320.0), (0.0, -19.9999, 0.0), 0, 'ORTHO'),      # (5) top-down (check only, not committed)
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 170.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE if i < 5 else '/tmp', '%s_%d.png' % (VER if i < 5 else 'uj_scratch', i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('urwisko_jaskini')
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
    print('LIGHTS', len(LIGHTS), [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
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
