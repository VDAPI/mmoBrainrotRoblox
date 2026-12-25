"""Urwisko z Jaskinią (swiat.urwisko-jaskini): the Wolf Den of Mroczny Bór (Duskwood, lvl 20-45), the werewolves' lair.

v02 (2026-12-24, after the critic's 70): the cliff over the cave's mouth is a wolf's head of weathered rock: the mouth is
its maw (fangs of pale stone over the clear height and beside the jambs), over it the muzzle, amber eyes deep under the
brow, the ears the highest point of the cliff, the ruff in splinters of rock to both sides. In the yard: two giant dead
trunks clawed to the pale wood at the way in with elk skulls nailed on them, the hunters' stakes broken through beside
them; in the west the Alpha's howling ledge, a prow of rock over the yard; in the east the bones of a giant elk; by the
mouth the menhir where the changed were chained at full moon, its chains torn; the hunters' torn banner, shield and
spears. The trampled earth runs from the way in to the mouth, the plaza and the Alpha's place. Gone since v01: webs, egg
sacs, mushrooms, the stream and the cascade, the plank litter, the sunk outcrops. v01's cliff blocks stay where they
were (the terrain is cut to them).

Units: 1 Blender unit = 1 stud. Origin = the centre of the cave mouth's floor at the face (the point of Data/Areas
`caves`); the forecourt and the approach are at -Y, the rock and the passage at +Y. Blender Z up, the GLB is Y up
(game: x, z, -y). One object per element group (urwisko_<group>), each with its own material slots, object origin
= bottom centre; the 1-stud marker cube `world_cave_cliff_01__ref` sits at the scene origin.

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234]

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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_cave_cliff_01'
PREFIX = 'urwisko_'

PAL = {
    # slate of the cliff (lighter up in the moonlight), wet dark rock, the black of the passage
    'skala': '#4E545B', 'skala2': '#5C6168', 'skala3': '#454A51', 'skala_j': '#737B85', 'skala_k': '#8790A0',
    'skala_m': '#2E3437', 'ciemny': '#1A1D22', 'mrok': '#050608', 'zwir': '#5F5A55', 'zwir2': '#6E6A64', 'kamyk': '#6B6F72',
    # moss, dry grass, trampled earth
    'mech': '#3F5638', 'mech2': '#4A6143', 'mech3': '#34452F', 'mech_z': '#2C3D28', 'zdzblo': '#6E7350', 'zdzblo2': '#565F42',
    'ziemia': '#4A3E33', 'ziemia2': '#3B3129',
    # roots, dead wood, the pale wood under the claws
    'kora': '#3B2E26', 'kora2': '#2E241E', 'korzen': '#4A3A2E', 'martwe': '#5A5048', 'martwe2': '#6B6056', 'rana': '#C2A67E',
    # the hunters' things
    'drewno': '#5E5246', 'deski': '#6E604E', 'belki': '#3F352C', 'drzazga': '#A08C6C', 'metal': '#3A3D44', 'rdza': '#6A4A38',
    'sukno': '#56657A', 'sukno2': '#7D7048', 'ogien': '#FFB35C',
    # bones, fangs of pale stone, the eyes, the moonstone
    'kosc': '#D6CFBE', 'kosc2': '#BEB5A0', 'oczodol': '#1A1512', 'kiel': '#B4B3A8', 'slepie': '#E89A3C',
    'ksiezyc': '#C8DCFF', 'ksiezyc2': '#8FB4F0',
}
EMIT = {'ogien': 3.0, 'slepie': 1.8, 'ksiezyc': 1.3, 'ksiezyc2': 1.0}
ROUGH = {'skala_m': 0.5, 'metal': 0.5, 'ksiezyc': 0.25, 'ksiezyc2': 0.25}
METAL = {'metal': 0.6}
CTX = {'c_ground': '#232C1E', 'c_plateau': '#161C14', 'c_ground2': '#3A3429', 'c_path': '#4A4036', 'c_pine': '#1B3123', 'c_pine2': '#203C2A',
       'c_trunk': '#2A211B', 'c_rock': '#3A3F45', 'c_far': '#28314A', 'c_far2': '#212940', 'c_man': '#C22A22'}
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
LIGHTS = []
SOLIDS = []   # the invisible collision of the new things: ('cyl', (x, y), r, (z0, z1)) or ('box', x, y, z, yaw degrees)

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


def drape(b, m, nz, thick, seed, hang=(0.4, 1.5)):
    """Moss or turf grown on a rock (its bmesh, scene coordinates before XF): the rock's own upward facets raised by
    `thick`, their edge running down the facets beside them: the green lies on the rock, no lid over it."""
    rr = random.Random(seed)
    b.normal_update()
    up = {f for f in b.faces if f.normal.z > nz}
    if not up:
        return
    out = bmesh.new()
    top, low = {}, {}
    for f in up:
        for v in f.verts:
            if v not in top:
                n = sum((g.normal for g in v.link_faces if g in up), Vector()).normalized()
                top[v] = out.verts.new(v.co + n * thick * rr.uniform(0.7, 1.3))
    for f in up:
        out.faces.new([top[v] for v in f.verts])
    for f in up:
        for lp in f.loops:
            e = lp.edge
            side = [g for g in e.link_faces if g not in up]
            if not side:
                continue
            for v in e.verts:
                if v in low:
                    continue
                fs = [g for g in v.link_faces if g not in up and any(h in up for ee in g.edges for h in ee.link_faces)]
                d = Vector()
                for g in fs:
                    n = g.normal
                    d += (Vector((0, 0, -1)) + n * n.z).normalized() * rr.uniform(*hang) + n * 0.1
                low[v] = out.verts.new(v.co + d / max(1, len(fs)))
            a, c = lp.vert, lp.link_loop_next.vert
            if low[a] is not low[c]:
                out.faces.new([low[a], low[c], top[c], top[a]])
    merge(out, m)


def hull(m, pts, M=None, moss=None):
    """moss = (material, least upward normal, thickness, seed)"""
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if moss:
        drape(b, *moss)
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


def rock(m, c, s, seed, n=11, flat=0.0, moss=None):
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
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))), moss=moss)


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


def chunk(m, x0, x1, z0, z1, depth, seed, front_jit=1.3, set_back=0.0, zb=None, moss=None):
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
    hull(m, pts, moss=moss)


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
    rock(m, (x, y, z + s[2] * 0.35), s, seed, 12 if max(s) < 4 else 18, flat=0.35 + 0.25 / s[2],
         moss=(('mech', 'mech2', 'mech3')[seed % 3], 0.55, 0.16, seed + 7, (0.2, 0.9)) if moss else None)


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
            # the rock pales upwards, where the moon reaches it
            zm = (z + z1) / 2
            mat = (('skala3', 'skala', 'skala3') if zm < 13 else ('skala', 'skala2', 'skala') if zm < 30
                   else ('skala2', 'skala_j', 'skala2'))[(k + band) % 3]
            ja = R.uniform(-1.6, 1.2) if x0 != MOUTH_HW + 0.6 and grp != 'skala_g' else 0.0
            jb = R.uniform(-1.2, 1.6) if x1 != -MOUTH_HW - 0.6 and grp != 'skala_g' else 0.0
            # the next band sets back or juts out a little: ledges, moss where the ledge shows
            nsb = R.uniform(-0.6, 1.8)
            moss = ((('mech' if band % 2 else 'mech2') if z1 < top else 'mech_z', 0.6, 0.22, 300 + k * 7 + band, (0.5, 2.2))
                    if (nsb - sb > 0.7 or z1 >= top) else None)
            chunk(mat, x0 - 0.3 + ja, x1 + 0.3 + jb, z - 0.4, z1, depth, 100 + k * 13 + band, set_back=sb, zb=zb, moss=moss)
            sb = nsb
            z = z1
            band += 1
        # the crown: a grassy mossy top over the block
        G = 'korona'
        rr = random.Random(500 + k)
        yb = yface(xm, top) + sb
        for j in range(2):
            rock(('skala2', 'skala3')[j], (xm + rr.uniform(-3, 3), yb + 5 + j * 8, top + 0.5), (rr.uniform(3, 5), 4, rr.uniform(1.5, 3)),
                 560 + k * 2 + j, 9, moss=('mech_z', 0.6, 0.2, 570 + k, (0.3, 1.0)))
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
                 (w, 9, h * 0.75), 700 + j + (sx > 0) * 10, 12, flat=0.4,
                 moss=('mech3', 0.7, 0.2, 720 + j, (0.5, 2.0)))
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
            rock('skala_m', (sx * (MOUTH_HW + 0.5), 2 + j * 2.4, z), (0.9, 2.2, 2.2), 820 + j + (sx > 0) * 9, 8)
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
    """Dead giant on the crown: a gnarled leaning trunk and bare crooked limbs against the sky."""
    rr = random.Random(seed)
    sx = -1 if x < 0 else 1
    p = Vector((x, y, z - 2.5))
    pts = [tuple(p)]
    for i in range(4):
        p = p + Vector((sx * h * 0.07 * (i - 0.5) + rr.uniform(-1, 1), -0.03 * h + rr.uniform(-0.8, 0.8), h / 4))
        pts.append(tuple(p))
    root_path('kora', pts, 2.9 * s, 1.3 * s, 7)
    for k in range(5):
        a = k * 1.25 + rr.uniform(-0.2, 0.2)
        limb('kora2', (x, y, z + 2.5 * s), (x + math.cos(a) * 5 * s, y + math.sin(a) * 5 * s, z - 1.0), 1.3 * s, 0.4, 5)
    for k in range(7):
        a = k * 2.4 + rr.uniform(-0.3, 0.3)
        base = Vector(pts[2 + k % 3])
        r = (0.85, 0.7, 0.8)[k % 3] * s
        mid = base + Vector((math.cos(a) * 5.5 * s, math.sin(a) * 3.0 * s, rr.uniform(2.0, 4.0) * s))
        tip = mid + Vector((math.cos(a + 0.6) * 4.5 * s, math.sin(a + 0.6) * 2.5 * s, rr.uniform(2.5, 6.0) * s))
        limb('kora', base, mid, r, r * 0.6, 5)
        limb('kora', mid, tip, r * 0.6, 0.05, 5)
        limb('kora2', mid, mid + Vector((math.cos(a - 0.9) * 3.5 * s, math.sin(a - 0.9) * 2 * s, rr.uniform(0.5, 3.5) * s)), r * 0.45, 0.04, 4)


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


def crystal_cluster(c, s, seed, m='ksiezyc'):
    rr = random.Random(seed)
    x, y, z = c
    rock('skala3', (x, y, z + 0.2 * s), (1.6 * s, 1.4 * s, 0.6 * s), seed, 8)
    for k in range(rr.randint(4, 6)):
        h = rr.uniform(1.4, 4.0) * s
        r = rr.uniform(0.3, 0.6) * s
        rot = (rr.uniform(-0.45, 0.45), rr.uniform(-0.45, 0.45), rr.uniform(0, 1))
        cx, cy = x + rr.uniform(-0.8, 0.8) * s, y + rr.uniform(-0.8, 0.8) * s
        cyl(m if k % 3 == 0 else 'ksiezyc2', (cx, cy, z - 0.2), r, h, 6, r * 0.9, rot)
        M = mtx((cx, cy, z - 0.2), rot)
        hull(m, [((r * 0.9) * math.cos(2 * math.pi * i / 6), (r * 0.9) * math.sin(2 * math.pi * i / 6), h) for i in range(6)]
             + [(0, 0, h + r * 1.6)], M)
    LIGHTS.append(((x, y - 1, z + 2.5 * s), 120 * s, (0.62, 0.78, 1.0)))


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


# ---------------------------------------------------------------- marks laid on what stands there
def surface(groups):
    """The meshes of these groups as one ray tree (scene coordinates)."""
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for g in groups:
        for b in BM.get(g, {}).values():
            b.verts.ensure_lookup_table()
            b.verts.index_update()
            n = len(verts)
            verts += [v.co.copy() for v in b.verts]
            faces += [[n + v.index for v in f.verts] for f in b.faces]
    return BVHTree.FromPolygons(verts, faces)


def scratch(tree_, c, n, L, w, seed, slant=0.35, count=4, gap=1.0, core='ciemny', pale='rana'):
    """Claw marks: `count` long gouges side by side round the point c, on the face of the mesh met against the direction n
    (out of it): the bark (or the weathered skin of the rock) torn off in one ragged pale patch, the dark cuts in it."""
    rr = random.Random(seed)
    n = Vector(n).normalized()
    up = (Vector((0, 0, 1)) - n * n.z).normalized()
    side = up.cross(n)
    for k in range(count):
        off = (k - (count - 1) / 2) * gap
        l = L * (1.0 - 0.13 * abs(k - (count - 1) / 2)) * rr.uniform(0.92, 1.06)
        a = Vector(c) + side * (off + slant * l / 2) + up * (l / 2 + rr.uniform(-0.3, 0.3))
        d = (-side * slant - up).normalized()
        across = d.cross(n).normalized()
        steps = 8
        for m, ww, up_ in ((pale, max(w, gap * 1.12), 0.06 + 0.012 * k), (core, w * 0.5, 0.15)):
            b = bmesh.new()
            row, last = [], None
            for i in range(steps + 1):
                t = i / steps
                wd = ww * math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.8 / 2
                o = a + d * l * t + across * math.sin(t * 3.0) * 0.016 * l
                pair = []
                for e in (-1, 1):
                    hit = tree_.ray_cast(o + across * e * wd + n * 5.0, -n, 9.0)
                    if hit[0] is None or abs((hit[0] - o).dot(n)) > 3.2 or abs(hit[1].dot(n)) < 0.35:
                        pair = None
                        break
                    pair.append(hit[0] + n * up_)
                depth = (pair[0] + pair[1]).dot(n) / 2 if pair else None
                if pair and last is not None and abs(depth - last) > 1.1:
                    pair = None
                last = depth if pair else None
                row.append([b.verts.new(p) for p in pair] if pair else None)
            for A, B in zip(row, row[1:]):
                if A and B:
                    f = b.faces.new((A[0], A[1], B[1], B[0]))
                    f.normal_update()
                    if f.normal.dot(n) < 0:
                        f.normal_flip()
            bg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
            mp = {v: bg.verts.new(v.co) for v in b.verts}
            for f in b.faces:
                bg.faces.new([mp[v] for v in f.verts])
            b.free()


def solid_cyl(x, y, r, z0, z1):
    SOLIDS.append(('cyl', (round(x, 2), round(y, 2)), round(r, 2), (round(z0, 1), round(z1, 1))))


def solid_box(x, y, z, yaw=0.0):
    SOLIDS.append(('box', x, y, z, yaw))


# ---------------------------------------------------------------- the wolf's head over the mouth
def tooth(m, a, tip, r, n=6, bend=(0, 0, 0)):
    """A curved fang from a to its tip, one skin of rings."""
    a, tip, c = Vector(a), Vector(tip), Vector(bend)
    q = (tip - a).to_track_quat('Z', 'Y').to_matrix()
    b = bmesh.new()
    rows = []
    for t, k in ((0.0, 1.0), (0.3, 0.9), (0.6, 0.66), (0.84, 0.34)):
        o = a + (tip - a) * t + c * math.sin(math.pi * t)
        rows.append([b.verts.new(o + q @ Vector((r * k * math.cos(i * math.tau / n), r * k * math.sin(i * math.tau / n), 0))) for i in range(n)])
    e = b.verts.new(tip)
    for A, B in zip(rows, rows[1:]):
        for i in range(n):
            b.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    for i in range(n):
        b.faces.new((rows[-1][i], rows[-1][(i + 1) % n], e))
    merge(b, m)


def head():
    """The rock over the mouth weathered into a wolf's head, the mouth its maw. Everything stands over the clear height
    (19.5) or beside the clear width (+-10); behind it the cliff's blocks as they were."""
    global G
    G = 'glowa'
    for s in (-1, 1):
        def P(*pts):
            return [(s * x, y, z) for x, y, z in pts]
        # the skull: forehead, cheekbone
        hull('skala2', P((0, -5.5, 45), (0, 1, 63), (0, 8, 63), (0, 8, 34), (10, 2.5, 62), (14.5, 5, 56), (17, 4, 47), (14, 0.5, 38),
                         (7, -3.6, 50), (13, -0.2, 50), (12, -0.4, 34), (5, -5, 40), (15, 8, 40), (10, 8, 62)))
        # the bridge of the muzzle and its side
        hull('skala_j', P((0, -17, 38.5), (3.6, -16, 37.6), (0, -5, 46.5), (4.2, -4.5, 45.5), (6.2, -5, 41), (5.4, -15, 34.5),
                          (0, -17, 34), (0, 0, 36), (8, 0, 36)))
        hull('skala2', P((0, -17, 35.5), (5.6, -15.5, 35.5), (6.0, -14.5, 30.5), (0, -16.2, 30.2), (8.8, -6, 37), (10.8, -3.5, 31),
                         (0, 0, 29.5), (10.5, 1, 27.5), (9.5, 1, 38), (0, 0, 38)))
        # the lip hanging over the corner of the maw
        hull('skala', P((5.9, -14.3, 32), (5.6, -14.6, 29.2), (9.4, -8.5, 25.4), (12.6, -4.2, 21.6), (14.2, -1.5, 24), (13.2, -1.6, 34),
                        (9.4, -6, 36), (10.7, 1.0, 23), (11, 1.5, 34)))
        # the brow, heavy over the eye
        hull('skala_j', P((1.2, -8.0, 45.0), (1.4, -6.8, 48.2), (7.5, -6.6, 49.6), (13.5, -3.6, 53.4), (17.0, 0.4, 54.0), (14.0, 1.5, 55.8),
                          (6, -2.5, 52.8), (15.2, -1.2, 50.6), (7.0, -5.8, 47.0), (2.0, -2, 50)))
        # the eye's hollow and the eye
        hull('ciemny', P((4.6, -6.0, 45.4), (13.0, -2.2, 50.2), (13.6, -1.4, 46.0), (9.0, -3.8, 42.6), (4.4, -5.5, 42.4), (8, 0, 46)))
        hull('slepie', P((5.8, -6.05, 43.9), (8.4, -5.25, 45.4), (11.6, -3.55, 46.9), (11.3, -3.4, 46.0), (8.8, -4.75, 44.4), (8, -3, 45.0)))
        # the ear: a blade of rock, its hollow facing the yard
        # (the left one broken off half way, its tip lying on the crown)
        if s > 0:
            hull('skala2', P((6.0, 1.5, 60), (16.5, 3.5, 54.5), (17.0, 8.5, 54), (7.0, 9, 60), (19.0, 4.8, 68), (17.6, 5.4, 81), (12.5, 3.2, 72)))
            hull('ciemny', P((9.0, 1.4, 61.5), (15.6, 2.7, 58.5), (17.7, 3.7, 67.5), (17.1, 4.7, 76.5), (13.4, 2.4, 70.5), (14, 5, 66)))
        else:
            hull('skala2', P((6.0, 1.5, 60), (16.5, 3.5, 54.5), (17.0, 8.5, 54), (7.0, 9, 60), (18.6, 4.6, 66), (18.0, 7.6, 70.5), (15.8, 3.6, 73.0), (11.6, 3.0, 69.5), (11.5, 7.5, 69)))
            hull('ciemny', P((9.0, 1.4, 61.5), (15.6, 2.7, 58.5), (17.4, 3.6, 65.5), (15.4, 2.9, 70.5), (12.4, 2.3, 68.0), (14, 5, 65)))
        # the ruff: splinters of rock swept back and down, longest at the cheek
        for k, (r0, h, tip, d, mt) in enumerate((
                ((13, 3.0, 55), 8, (25.5, 5.0, 60.5), 5, 'skala_j'), ((14, 2.0, 49), 10, (31.0, 1.5, 47.0), 6, 'skala2'),
                ((14, 1.0, 41), 10, (32.5, -2.5, 33.5), 6, 'skala_j'), ((13, 0.0, 33), 9, (29.0, -4.5, 21.5), 6, 'skala2'),
                ((12.6, -0.5, 25.5), 8, (22.5, -5.0, 11.5), 5, 'skala'))):
            x, y, z = r0
            tx, ty, tz = tip
            hull(mt, P((x, y - d * 0.55, z), (x, y - d * 0.2, z + h * 0.55), (x, y - d * 0.2, z - h * 0.5), (x, y + d, z + h * 0.5), (x, y + d, z - h * 0.5),
                       ((x + tx) / 2 + 1, (y + ty) / 2 - d * 0.55, (z + tz) / 2 + h * 0.16), ((x + tx) / 2 - 1.5, (y + ty) / 2 - d * 0.2, (z + tz) / 2 - h * 0.42),
                       ((x + tx) / 2, (y + ty) / 2 + d * 0.8, (z + tz) / 2 + h * 0.3), (tx, ty, tz)))
        # fangs of the upper jaw: the canine, the small front ones, the side ones by the jamb
        tooth('kiel', (s * 5.6, -13.4, 31.0), (s * 6.0, -12.6, 20.4), 1.45, bend=(s * 0.6, -0.6, 0))
        for x, y, z, l, r in ((1.3, -15.6, 30.8, 3.6, 0.8), (3.4, -15.0, 30.8, 4.2, 0.85), (8.4, -9.4, 27.5, 5.0, 0.95),
                              (10.6, -6.6, 25.0, 5.0, 0.9), (12.2, -4.4, 23.2, 4.2, 0.8)):
            tooth('kiel', (s * x, y, z), (s * (x + 0.1), y + 0.5, z - l), r, 5, bend=(s * 0.15, -0.25, 0))
    for k, (x, y, z, q, mt) in enumerate(((-19.5, 4.5, 58.0, 4.2, 'skala'), (20.5, 5.5, 57.0, 3.6, 'skala2'), (3.5, 5.0, 63.0, 3.8, 'skala_j'), (-4.5, 7.0, 63.0, 4.6, 'skala2'),
                                          (-12.2, 0.6, 40.5, 2.6, 'skala'), (13.0, 0.4, 36.0, 2.4, 'skala2'), (-6.4, -3.4, 38.0, 1.9, 'skala_j'), (22.0, 5.0, 42.0, 4.0, 'skala2'),
                                          (-23.0, 5.0, 40.0, 4.4, 'skala'))):
        rock(mt, (x, y, z), (q * 1.25, q * 0.8, q), 900 + k, 11, moss=('mech3', 0.6, 0.18, 910 + k, (0.3, 1.4)))
    # the nose
    hull('ciemny', [(s * x, y, z) for s in (-1, 1) for x, y, z in ((2.9, -17.6, 38.0), (3.7, -16.6, 36.2), (2.2, -17.9, 33.4), (1.0, -18.4, 36.5),
                                                                    (2.6, -15.5, 38.9), (2.4, -15.0, 33.6))])
    # furrows between the brows: the head is rock, cracked and mossy on its ledges
    for s in (-1, 1):
        hull('ciemny', [(s * 0.5, -6.9, 51.5), (s * 0.9, -6.3, 51.5), (s * 2.6, -1.9, 59.5), (s * 2.3, -2.0, 59.5), (s * 1.2, -1.5, 55)])
    G = 'szczeka'
    # the lower jaw: two ridges of rock beside the way, their fangs standing up
    for s in (-1, 1):
        for k, (x, y, sx, sy, sz) in enumerate(((14.6, -2.5, 3.2, 3.6, 5.0), (14.8, -7.5, 3.0, 3.6, 3.4), (14.2, -11.6, 2.6, 2.8, 2.4))):
            rock(('skala2', 'skala', 'skala3')[k], (s * x, y, sz * 0.3), (sx, sy, sz), 880 + k + (s > 0) * 5, 12, flat=0.5,
                 moss=('mech3', 0.75, 0.15, 890 + k, (0.2, 0.7)) if k else None)
            solid_cyl(s * (x + 0.6), y + 0.3 * k, (2.8, 2.7, 2.2)[k], -0.5, sz * 0.9)
        tooth('kiel', (s * 13.2, -12.2, -0.9), (s * 12.0, -13.6, 12.0), 1.75, 7, bend=(s * 0.9, -0.5, 0))
        solid_cyl(s * 13.1, -12.4, 1.5, -0.5, 10.5)
        for x, y, h, r in ((13.0, -8.6, 7.0, 1.15), (12.9, -5.4, 6.0, 1.05), (15.6, -14.0, 4.6, 0.95)):
            tooth('kiel', (s * x, y, -0.5), (s * (x - 0.5), y - 0.4, h), r, 6, bend=(s * 0.35, 0, 0))
    solid_box((-9.0, 9.0), (-15.0, 0.0), (30.0, 40.0))
    solid_box((-14.0, 14.0), (-3.5, 6.0), (36.0, 61.0))
    LIGHTS.append(((-8.5, -9.0, 45.5), 260, (1.0, 0.62, 0.22)))
    LIGHTS.append(((8.5, -9.0, 45.5), 260, (1.0, 0.62, 0.22)))


def trees_and_roots():
    global G
    G = 'drzewa'
    for (x, dy, h, s, seed) in ((-41.0, 6.0, 25.0, 1.0, 41), (43.0, 6.0, 23.0, 0.95, 43)):
        z = crest(x)
        tree(x, yface(x, z) + dy, z, h, s, seed)
        solid_cyl(x, yface(x, z) + dy, 3.0, z - 1.5, z + h)
    # roots over the face beside the head
    G = 'korzenie'
    for (x0, x1, zt, ze, r, seed, gr) in ((-39, -44, crest(-39), 0.8, 1.7, 71, 5), (-36, -33, crest(-36), 9.0, 1.2, 72, 0),
                                          (-46, -56, crest(-46), 11.0, 1.1, 73, 0), (41, 38, crest(41), 0.8, 1.7, 76, 5),
                                          (46, 55, crest(46), 9.0, 1.2, 77, 0), (37, 31, crest(37), 14.0, 1.0, 78, 0)):
        face_root(x0, x1, zt, ze, r * 0.85, seed, 3.0, ground_run=gr, m='korzen' if seed % 2 else 'kora')


def curtains():
    """Moss hanging from the ledges of the wings (ragged sheets on the rock), none on the head."""
    global G
    G = 'mech'
    for i, (x, z, w, L) in enumerate(((-34, 24, 3.5, 7), (-50, 21, 3.0, 6), (-59, 14, 2.6, 5), (33, 26, 3.4, 7), (50, 18, 3.0, 6), (59, 13, 2.6, 5))):
        moss_curtain((x, yface(x, z) - 1.6, z), w, L, 920 + i)


# ---------------------------------------------------------------- the yard
CIRCLES = [(18.0, -30.0, 17.0), (-14.0, -45.0, 19.0), (-7.0, -40.0, 24.0)]   # kept free of anything solid


def seg_d(x, y, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    return math.hypot(x - ax - (bx - ax) * t, y - ay - (by - ay) * t)


WAY = [(-1.5, -75.0), (-1.5, -70.0), (1.0, -56.0), (3.0, -40.0), (1.0, -24.0), (0.0, -8.0), (0.0, 9.0)]
SIDE = [[(2.0, -46.0), (-6.0, -46.0), (-14.0, -45.0)], [(2.0, -30.0), (10.0, -29.0), (18.0, -30.0)], [(18.0, -30.0), (28.0, -32.0)],
        [(-14.0, -45.0), (-26.0, -40.0), (-32.0, -36.0)]]


def worn(x, y):
    """How deep inside the trampled earth the point lies (under 0: the grass)."""
    d = max(4.6 - seg_d(x, y, a, b) for a, b in zip(WAY, WAY[1:]))
    for line in SIDE:
        d = max(d, max(3.0 - seg_d(x, y, a, b) for a, b in zip(line, line[1:])))
    d = max(d, 12.5 - math.hypot(x + 14, (y + 45) * 1.12), 10.5 - math.hypot((x - 18) * 0.95, y + 30))
    return d + 0.9 * math.sin(x * 0.55 + 1.3 * math.sin(y * 0.31)) + 0.8 * math.sin(y * 0.62 + 0.9 * math.sin(x * 0.43))


def earth_z(x, y):
    d = worn(x, y)
    return -0.45 if d < -1.2 else min(0.24, -0.02 + 0.13 * d) + 0.05 * math.sin(x * 1.1) * math.sin(y * 0.9)


def forecourt():
    global G
    G = 'ziemia'
    # the trampled earth: a low sheet whose edges run under the ground, darker where the paws go most
    st = 1.7
    b = {}
    nx, ny = int(72 / st), int(98 / st)
    grid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = -37 + i * st, -87 + j * st
            if (i % nx) and (j % ny):
                x += 0.35 * math.sin(i * 2.3 + j * 5.1)
                y += 0.35 * math.sin(i * 4.7 + j * 1.9)
            grid[i, j] = (x, y, earth_z(x, y) if y < 0.0 else max(-0.45, min(0.12, earth_z(x, y))))
    for i in range(nx):
        for j in range(ny):
            for t in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
                ps = [grid[c] for c in t]
                if max(p[2] for p in ps) < -0.12 or (max(p[1] for p in ps) > 0 and max(abs(p[0]) for p in ps) > 9.6):
                    continue
                d = sum(worn(p[0], p[1]) for p in ps) / 3
                poly('ziemia2' if d > 3.4 + 0.8 * math.sin(ps[0][0] * 0.8) else 'ziemia', ps)
    # tracks of the pack in it: a pad and four toes with claws, a hand's breadth longer than a player's foot
    t_ = surface(['ziemia'])
    G = 'tropy'
    rr = random.Random(5)
    tracks = []
    for line, n0 in ((WAY, 15), (SIDE[0], 3), (SIDE[1], 3)):
        L = sum(math.dist(a, c) for a, c in zip(line, line[1:]))
        for k in range(n0):
            s_ = (k + 0.6) * L / n0
            for a, c in zip(line, line[1:]):
                l = math.dist(a, c)
                if s_ <= l:
                    t = s_ / l
                    x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t
                    an = math.atan2(c[1] - a[1], c[0] - a[0])
                    o = (1.5 if k % 2 else -1.5) + rr.uniform(-0.4, 0.4)
                    tracks.append((x - math.sin(an) * o, y + math.cos(an) * o, an - math.pi / 2 + rr.uniform(-0.2, 0.2)))
                    break
                s_ -= l
    for x, y, a in tracks:
        if worn(x, y) < 2.0 or y > -2:
            continue
        c, s_ = math.cos(a), math.sin(a)
        def T(u, v):
            px, py = x + u * c - v * s_, y + u * s_ + v * c
            return (px, py, t_.ray_cast(Vector((px, py, 5)), Vector((0, 0, -1)), 9)[0].z + 0.045)   # pressed on the sheet itself
        poly('ciemny', [T(0.42 * math.cos(t) * 1.25, -0.25 + 0.42 * math.sin(t)) for t in [i * math.pi / 3 for i in range(6)]])
        for u, v in ((-0.62, 0.32), (-0.24, 0.66), (0.24, 0.66), (0.62, 0.32)):
            poly('ciemny', [T(u - 0.16, v - 0.16), T(u + 0.16, v - 0.16), T(u + 0.17, v + 0.16), T(u * 1.12, v + 0.52), T(u - 0.17, v + 0.16)])
    # boulders round the yard, none in its circles
    G = 'glazy'
    for i, (x, y, s) in enumerate(((-26, -14.5, 3.2), (-31.5, -10.5, 4.6), (27, -9, 3.0), (-47, -55, 4.4), (-55, -48, 5.0), (60, -8, 4.4),
                                   (43, -60, 3.8), (36, -66, 2.6), (-41, -63, 2.8), (-58, 8, 3.8), (62, 2, 3.4), (56, -50, 4.8), (62, -40, 4.0),
                                   (50, -22, 3.4), (-24, -5, 2.6), (24.5, -4, 3.4))):
        ss = (s * rr.uniform(1.0, 1.35), s, s * rr.uniform(0.85, 1.25))
        boulder((x, y, 0.0), ss, 1800 + i, moss=i % 4 != 3, m=('skala2', 'skala', 'skala3')[i % 3])
        solid_cyl(x, y, 0.82 * max(ss[0], ss[1]), -0.5, ss[2] * 1.12)
    # scree against the cliff's foot
    G = 'piarg'
    for i in range(64):
        x = rr.uniform(-62, 62)
        if abs(x) < 18:
            continue
        s = rr.uniform(0.6, 2.0) * (1.5 if rr.random() < 0.2 else 1.0)
        y = yface(x) - rr.uniform(0.3, 5.0)
        rock(('zwir', 'zwir2', 'skala2', 'kamyk')[i % 4], (x, y, s * 0.25), (s * 1.2, s, s * 0.8), 1600 + i, 8)
    # stones kicked to the edges of the way
    for i in range(46):
        y = rr.uniform(-84, -14)
        k = max(0, min(len(WAY) - 2, sum(1 for p in WAY if p[1] < y) - 1))
        a, c = WAY[k], WAY[k + 1]
        x = a[0] + (c[0] - a[0]) * (y - a[1]) / (c[1] - a[1]) + (rr.choice((-1, 1)) * rr.uniform(5.2, 7.0))
        if worn(x, y) > 0.5:
            continue
        s = rr.uniform(0.35, 0.8)
        rock('kamyk' if i % 3 else 'zwir2', (x, y, s * 0.15), (s * 1.3, s, s * 0.7), 1720 + i, 7)
    G = 'pnie'
    for c, rz, L, r, seed in (((-31.1, -68.3, 0.0), 0.35, 16, 1.5, 1920), ((33.0, -57.0, 0.0), 2.45, 17, 1.4, 1931)):
        fallen_trunk(c, rz, L, r, seed)
        yaw = math.degrees(rz)
        ca, sa = math.cos(rz), math.sin(rz)
        solid_box((c[0] - L / 2, c[0] + L / 2), (c[1] - r, c[1] + r), (-0.3, r * 1.8), yaw)
        px, py = c[0] - ca * (L / 2 + 0.8), c[1] - sa * (L / 2 + 0.8)
        solid_box((px - 0.9, px + 0.9), (py - r * 2.3, py + r * 2.3), (-0.3, r * 3.2), yaw)
    t_ = surface(['pnie'])
    scratch(t_, (-33.5, -70.4, 2.0), (0.3, -0.9, 0.5), 4.0, 0.4, 61, slant=0.9, gap=0.8)


def ledge():
    """The Alpha's howling ledge on the west side: a prow of rock rising over the yard, its foot out of the free circle."""
    global G
    G = 'polka'
    M = Matrix.Identity(4)
    # the foot: three shouldered masses
    for k, (c, s, m) in enumerate((((-49, -23, 0), (10.5, 9.5, 13), 'skala3'), ((-57, -13, 0), (9, 10, 11), 'skala'),
                                   ((-43.5, -34.5, 0), (6.5, 6.0, 8.5), 'skala'), ((-58, -31, 0), (7.5, 8, 8), 'skala3'),
                                   ((-42, -17, 0), (5.5, 5.5, 6.5), 'skala2'))):
        rock(m, (c[0], c[1], s[2] * 0.36), (s[0], s[1], s[2] * 0.8), 1500 + k * 3, 14, flat=0.62, moss=('mech3', 0.72, 0.2, 1510 + k, (0.4, 1.8)))
        solid_box((round(c[0] - s[0] * 0.72, 1), round(c[0] + s[0] * 0.72, 1)), (round(c[1] - s[1] * 0.72, 1), round(c[1] + s[1] * 0.72, 1)), (-0.5, round(s[2] * 0.95, 1)))
    # the prow: a spur of three broken beds of rock, each reaching farther out over the yard, its back a way up
    for k, (m, z0, z1, a, c, w0, w1, dz) in enumerate((('skala', 6.5, 12.0, (-60, -7), (-41.5, -28.0), 8.0, 4.6, 1.8), ('skala2', 11.0, 15.6, (-58, -9), (-37.6, -32.2), 6.8, 3.4, 3.2),
                                                       ('skala_j', 14.8, 18.4, (-55, -12), (-33.6, -36.6), 5.4, 1.5, 4.6))):
        rr = random.Random(1540 + k)
        a, c = Vector((a[0], a[1], 0)), Vector((c[0], c[1], 0))
        d = (c - a).normalized()
        q = Vector((-d.y, d.x, 0))
        pts = []
        for t, w in ((0.0, w0), (0.3, w0 * 1.1), (0.62, (w0 + w1) * 0.55), (0.88, w1), (1.0, w1 * 0.35)):
            up = dz * t ** 1.6
            for o in (-1, 1):
                p = a + (c - a) * t + q * o * w * rr.uniform(0.9, 1.1)
                pts.append(p + Vector((0, 0, z1 + up + rr.uniform(-0.3, 0.3))))
                pts.append(p - q * o * w * 0.28 - d * 1.5 + Vector((0, 0, z0 + up * 0.55 + (1.6 if t == 1.0 else 0.0))))
        hull(m, pts, moss=('mech3', 0.75, 0.15, 1530 + k, (0.2, 0.9)) if k < 2 else None)
    for i in range(4):
        cx, cy = -57 + i * 5.6, -9.5 - i * 6.4
        solid_box((round(cx - 4.4, 1), round(cx + 4.4, 1)), (round(cy - 4.4, 1), round(cy + 4.4, 1)), (7.0 + i * 1.6, 18.2 + i * 1.0), -49)
    t_ = surface(['polka'])
    scratch(t_, (-41.0, -34.5, 5.6), (0.75, -0.55, 0.25), 5.0, 0.62, 62, gap=1.05, pale='skala_k')
    scratch(t_, (-46.0, -31.0, 13.5), (0.6, -0.8, 0.0), 4.0, 0.5, 63, slant=-0.4, gap=0.9, count=3, pale='skala_k')
    crystal_cluster((-36.0, -26.0, 0.0), 0.9, 1405)
    G = 'kosci'
    bone_pile((-35.0, -39.0, 0.0), 7, 2106)
    bone_pile((-46.0, -16.0, 16.8), 5, 2107)


def antler(c, s, sx, seed, m='kosc2'):
    """One broad elk antler from the skull's side c, spreading to sx: the beam, the palm and its tines (local axes)."""
    rr = random.Random(seed)
    c = Vector(c)
    a1 = c + Vector((sx * 0.75, 0.25, 0.75)) * s
    a2 = c + Vector((sx * 1.15, 0.3, 1.95)) * s
    limb(m, c, a1, 0.26 * s, 0.22 * s, 5)
    limb(m, a1, a2, 0.24 * s, 0.24 * s, 5)
    limb(m, a1, a1 + Vector((sx * 0.5, -1.2, 0.5)) * s, 0.18 * s, 0.0, 4)
    palm = [(-0.3, 0.0), (0.35, -0.2), (1.15, 1.0), (1.2, 2.2), (0.35, 2.7), (-0.25, 1.4)]
    pts = []
    for u, v in palm:
        for t in (-0.12, 0.12):
            pts.append(a2 + Vector((sx * u, t + 0.14 * u, v)) * s)
    hull(m, pts)
    for (u, v), (du, dv) in zip(((0.7, 0.3), (1.12, 1.0), (1.2, 1.8), (0.95, 2.4), (0.4, 2.65)), ((0.8, 0.1), (0.95, 0.5), (0.8, 0.9), (0.45, 1.2), (-0.1, 1.2))):
        p = a2 + Vector((sx * u, 0.14 * u, v)) * s
        limb(m, p - Vector((sx * du, 0, dv)) * 0.2 * s, p + Vector((sx * du, 0.08, dv)) * s * rr.uniform(0.85, 1.1), 0.17 * s, 0.0, 4)


def elk_skull(s, seed=1, horns=True, tilt=0.0):
    """An elk's skull (local: the snout to -y and down, the brow at the origin), old and bleached."""
    hull('kosc', [(x * s, y * s, z * s) for x, y, z in ((-0.62, 0.3, 0.45), (0.62, 0.3, 0.45), (-0.7, -0.3, 0.1), (0.7, -0.3, 0.1), (-0.5, 0.5, -0.5), (0.5, 0.5, -0.5),
                                                        (-0.4, -0.55, 0.35), (0.4, -0.55, 0.35), (-0.45, -0.6, -0.55), (0.45, -0.6, -0.55))])
    hull('kosc', [(x * s, y * s, z * s) for x, y, z in ((-0.42, -0.45, 0.33), (0.42, -0.45, 0.33), (-0.46, -0.4, -0.45), (0.46, -0.4, -0.45),
                                                        (-0.3, -2.3, -0.18), (0.3, -2.3, -0.18), (-0.34, -2.35, -0.6), (0.34, -2.35, -0.6), (0, -1.4, 0.18))])
    for sx in (-1, 1):
        hull('oczodol', [(sx * x * s, y * s, z * s) for x, y, z in ((0.50, -0.50, 0.30), (0.74, -0.18, 0.28), (0.76, -0.16, -0.06), (0.60, -0.56, -0.06), (0.4, -0.2, 0.1))])
        hull('oczodol', [(sx * x * s, y * s, z * s) for x, y, z in ((0.06, -2.34, -0.10), (0.24, -2.40, -0.22), (0.20, -2.42, -0.42), (0.06, -1.7, 0.10), (0.18, -1.8, -0.02), (0.1, -2.0, -0.3))])
        if horns:
            antler((sx * 0.55 * s, 0.25 * s, 0.35 * s), s, sx, seed + (sx > 0))


def elk():
    """East of the yard: the bones of a giant elk the pack brought down long ago, clean and old, on a low rise."""
    global G
    G = 'wzgorek'
    rr = random.Random(77)
    hull('ziemia', [(47 + 15 * math.cos(a) * rr.uniform(0.9, 1.1), -39 + 10.5 * math.sin(a) * rr.uniform(0.9, 1.1), -0.6) for a in [i * math.tau / 14 for i in range(14)]] +
         [(47 + 11 * math.cos(a) * rr.uniform(0.9, 1.1), -39 + 7.2 * math.sin(a) * rr.uniform(0.9, 1.1), 1.1 + rr.uniform(-0.15, 0.25)) for a in [i * math.tau / 11 for i in range(11)]])
    solid_box((37.5, 56.5), (-44.5, -33.5), (-0.6, 1.1))
    G = 'los'
    with place((46.0, -39.0, 1.0), rz=0.12):
        # the spine along x (the head to -x, the yard), arching over its lying ribs
        sp = [Vector((-9 + i * 1.7, 0.25 * math.sin(i * 0.9), 5.6 + 2.0 * math.sin(math.pi * min(1, (i + 1.5) / 12)) - 0.10 * i)) for i in range(12)]
        for i, p in enumerate(sp):
            blob('kosc2', tuple(p), (0.72, 0.62, 0.62), 2500 + i, 8)
            hull('kosc', [p + Vector(q) for q in ((-0.3, -0.12, 0.3), (0.3, -0.12, 0.3), (-0.3, 0.12, 0.3), (0.3, 0.12, 0.3), (0.25, 0, 1.5 - 0.06 * i), (0.55, 0, 1.4 - 0.06 * i))])
            if i:
                limb('kosc2', sp[i - 1], p, 0.34, 0.34, 5)
        for i in range(1, 9):
            p = sp[i]
            w = 3.4 + 1.1 * math.sin(math.pi * i / 9)
            for sy in (-1, 1):
                if (i, sy) in ((4, -1), (7, 1)):
                    continue
                q = [p, p + Vector((0.2, sy * w * 0.72, -0.4)), p + Vector((0.5, sy * w, -p.z * 0.5)), Vector((p.x + 0.9, sy * w * 0.8, -0.3))]
                for a, c, r0, r1 in zip(q, q[1:], (0.36, 0.38, 0.32), (0.38, 0.32, 0.2)):
                    limb('kosc', a, c, r0, r1, 5)
                ax, ay = 46.0 + (p.x + 0.8) * math.cos(0.12) - sy * w * 0.85 * math.sin(0.12), -39.0 + (p.x + 0.8) * math.sin(0.12) + sy * w * 0.85 * math.cos(0.12)
                solid_cyl(ax, ay, 0.5, 0.0, 5.0)
        # two ribs fallen beside it, the pelvis on the ground
        for a, c in (((-0.5, -6.0, 0.2), (4.0, -6.8, 0.25)), ((4.0, 5.6, 0.2), (8.0, 6.6, 0.2))):
            m_ = (Vector(a) + Vector(c)) / 2 + Vector((0, 0, 0.9))
            limb('kosc', a, m_, 0.22, 0.34, 5)
            limb('kosc', m_, c, 0.34, 0.2, 5)
        for sy in (-1, 1):
            hull('kosc2', [(9.4, sy * 0.3, 3.6), (11.8, sy * 0.4, 3.0), (10.2, sy * 2.2, 4.8), (12.2, sy * 2.0, 2.6), (10.6, sy * 1.0, 0.0), (11.8, sy * 1.6, -0.2), (11.0, sy * 1.2, 4.6)])
    # the skull before it, laid on its jaw towards the yard, its antlers up
    with place((36.4, -40.4, 1.75), rz=-math.pi / 2 + 0.35, rx=0.10):
        with scaled(2.5):
            elk_skull(1.0, 2550)
    solid_box((32.0, 38.4), (-43.0, -38.6), (0.0, 3.2), 20)
    solid_cyl(47.0, -38.6, 0.9, 0.0, 6.0)
    G = 'kosci'
    bone_pile((40.0, -31.0, 0.0), 6, 2104)
    bone_pile((53.0, -47.5, 0.0), 6, 2105)


def chain(pts, s, m='metal', seed=0):
    """Links along a line of points, each lying across the one before it."""
    P = [Vector(p) for p in pts]
    L = [0.0]
    for a, c in zip(P, P[1:]):
        L.append(L[-1] + (c - a).length)
    n = max(2, int(L[-1] / (0.95 * s)))
    for i in range(n):
        t = (i + 0.5) * L[-1] / n
        k = max(j for j in range(len(P) - 1) if L[j] <= t)
        a, c = P[k], P[k + 1]
        d = (c - a).normalized()
        p = a + d * (t - L[k])
        u = d.cross(Vector((0.3, 0.2, 1.0))).normalized()
        w = u.cross(d) if i % 2 else u
        h = 0.62 * s
        for o in (-1, 1):
            beam(m, p + w * o * 0.27 * s - d * h * 0.8, p + w * o * 0.27 * s + d * h * 0.8, 0.17 * s)
            beam(m, p - w * 0.27 * s + d * o * h * 0.8, p + w * 0.27 * s + d * o * h * 0.8, 0.17 * s)


def shackle(c, r, rz, m='rdza', gap=1.0):
    """An open iron cuff lying on the ground."""
    with place(c, rz=rz):
        n = 9
        for i in range(n):
            a0, a1 = gap + (math.tau - gap) * i / n, gap + (math.tau - gap) * (i + 1) / n
            hull(m, [(q * math.cos(a), q * math.sin(a), z) for a in (a0, a1) for q in (r, r * 0.78) for z in (-0.1, 0.38)])


def menhir():
    """The menhir by the mouth where the changed were chained at full moon: clawed all over, its chains torn."""
    global G
    G = 'menhir'
    x, y = 35.0, -15.0
    rr = random.Random(31)
    pts = []
    for z, w, d in ((-0.6, 3.4, 2.7), (3.5, 3.5, 2.8), (8.0, 3.0, 2.4), (12.5, 2.4, 1.9), (15.0, 1.5, 1.2)):
        for k in range(8):
            a = (k + 0.5) * math.tau / 8 + rr.uniform(-0.12, 0.12)
            pts.append((w * math.cos(a) * rr.uniform(0.9, 1.08), d * math.sin(a) * rr.uniform(0.9, 1.08), z + (rr.uniform(-0.3, 0.3) if z > 0 else 0)))
    pts.append((0.8, 0, 17.0))
    with place((x, y, 0.0), rz=-0.55, rx=0.06, ry=0.05):
        hull('skala_j', pts, moss=('mech3', 0.7, 0.12, 32, (0.2, 0.6)))
    solid_cyl(x, y, 3.2, -0.5, 15.0)
    t_ = surface(['menhir'])
    out = Vector((-math.sin(0.55), -math.cos(0.55), 0.0))
    scratch(t_, (x + out.x * 2 - 0.2, y + out.y * 2, 10.2), out, 6.4, 0.7, 64, gap=1.05, pale='skala_k')
    scratch(t_, (x + 1.0, y - 2.4, 5.2), out, 3.6, 0.55, 65, gap=0.85, slant=-0.5, count=3, pale='skala_k')
    # the chain round its waist, the ends torn and lying in the yard
    ring = []
    for i in range(13):
        a = i * math.tau / 12
        d = Vector((math.cos(a), math.sin(a), 0))
        hit = t_.ray_cast(Vector((x, y, 7.2 + 0.5 * math.sin(a * 2 + 1))) + d * 9, -d, 12)
        ring.append(hit[0] + d * 0.16)
    chain(ring, 1.0)
    for a, end, sd in ((-2.6, (27.8, -20.5), 1), (-1.1, (34.5, -26.5), 2)):
        d = Vector((math.cos(a), math.sin(a), 0))
        hit = t_.ray_cast(Vector((x, y, 6.8)) + d * 9, -d, 12)[0] + d * 0.2
        low = t_.ray_cast(Vector((x, y, 1.2)) + d * 9, -d, 12)[0] + d * 0.3
        mid = Vector(((low.x + end[0]) / 2 + 1.0, (low.y + end[1]) / 2 - 0.8, 0.22))
        chain([hit, low, low + d * 0.9 + Vector((0, 0, -0.98)), mid, (end[0], end[1], 0.22)], 1.0)
        shackle((end[0] - 0.5, end[1] - 1.0, 0.12), 1.0, sd * 1.7)
    G = 'ksiezyc'
    crystal_cluster((38.8, -12.0, 0.0), 1.05, 1401)
    crystal_cluster((31.0, -11.4, 0.0), 0.8, 1402)


# ---------------------------------------------------------------- the way in: clawed trunks, the broken stakes
def clawed_trunk(x, y, h, r, seed, lean):
    rr = random.Random(seed)
    n = 9
    rings = []
    zs = (-0.8, 0.8, 2.6, 6.0, 11.0, h * 0.68, h * 0.86)
    ks = (1.75, 1.45, 1.12, 1.0, 0.94, 0.84, 0.76)
    lob = [rr.uniform(0.86, 1.14) for _ in range(n)]
    for z, k in zip(zs, ks):
        cx, cy = x + lean * z + 0.25 * math.sin(z * 0.35 + seed), y + 0.02 * z
        rings.append([Vector((cx + r * k * lob[i] * math.cos(i * math.tau / n + z * 0.03), cy + r * k * lob[i] * math.sin(i * math.tau / n + z * 0.03), z)) for i in range(n)])
    b = bmesh.new()
    R_ = [[b.verts.new(p) for p in ring] for ring in rings]
    for A, B in zip(R_, R_[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.faces.new((A[i], A[j], B[j], B[i]))
    merge(b, 'martwe')
    # torn off at the top: long splinters of pale wood round a dark heart
    top = rings[-1]
    c = sum(top, Vector()) / n
    b = bmesh.new()
    b.faces.new([b.verts.new(p) for p in top])
    merge(b, 'kora2')
    for i in range(n):
        p, q = top[i], top[(i + 1) % n]
        hh = rr.choice((1.4, 2.6, 4.6, 6.2)) * (h / 24)
        inn = (p + q) / 2 + (c - (p + q) / 2) * 0.35
        hull('martwe2' if i % 2 else 'rana', [p - Vector((0, 0, 0.3)), q - Vector((0, 0, 0.3)), inn, (p + q) / 2 * 0.8 + c * 0.2 + Vector((0, 0, hh - c.z * 0.0))])
    # roots gripping the ground
    for k in range(6):
        a = k * math.tau / 6 + rr.uniform(-0.25, 0.25)
        L = r * rr.uniform(2.3, 3.0)
        d = Vector((math.cos(a), math.sin(a), 0))
        limb('martwe', Vector((x, y, 2.2)) + d * r * 0.8, Vector((x, y, 0.35)) + d * L * 0.72, r * 0.42, r * 0.24, 5)
        limb('martwe', Vector((x, y, 0.35)) + d * L * 0.72, Vector((x, y, -0.4)) + d * L, r * 0.24, 0.08, 5)
    # stubs of broken boughs
    for z, a, l in ((h * 0.55, rr.uniform(0.2, 1.2), 3.2), (h * 0.72, rr.uniform(2.2, 3.0), 2.6)):
        cc = Vector((x + lean * z, y, z))
        d = Vector((math.cos(a), math.sin(a), 0.55)).normalized()
        limb('martwe', cc + d * r * 0.5, cc + d * (r * 0.8 + l), r * 0.32, r * 0.16, 5)
        limb('rana', cc + d * (r * 0.8 + l - 0.1), cc + d * (r * 0.8 + l + 1.1), r * 0.14, 0.0, 4)
    solid_cyl(x, y, r * 1.15, -0.5, h * 0.9)


def way_in():
    global G
    for x, h, seed, lean in ((-13.6, 27.0, 11, -0.035), (13.2, 23.0, 12, 0.05)):
        G = 'pien_l' if x < 0 else 'pien_p'
        y = -68.0
        clawed_trunk(x, y, h, 2.35, seed, lean)
        t_ = surface([G])
        s = 1 if x < 0 else -1
        scratch(t_, (x + s * 0.4 + lean * 7, y - 2, 5.0), (s * 0.25, -1, 0), 5.0, 0.62, seed, gap=0.92, slant=s * 0.3)
        scratch(t_, (x + lean * 18, y - 2, h * 0.70), (s * 0.1, -1, 0), 4.2, 0.5, seed + 1, gap=0.75, slant=-s * 0.35)
        scratch(t_, (x + s * 1.6 + lean * 9, y + 0.6, 8.6), (s, 0.35, 0), 5.6, 0.6, seed + 2, gap=0.9, slant=0.3)
        scratch(t_, (x + lean * 9, y + 2, 9.0), (0, 1, 0), 6.0, 0.6, seed + 3, gap=0.9, slant=-0.3)
        # the elk's skull nailed on, facing whoever comes
        zz = 11.0 if x < 0 else 10.4
        hit = t_.ray_cast(Vector((x + lean * zz, y - 9, zz)), Vector((0, 1, 0)), 12)[0]
        with place((hit.x, hit.y - 0.85, zz), rx=0.62):
            elk_skull(1.35, 30 + seed)
        # the strips of a cloak caught under it
        for k in range(3):
            zc = zz - 2.8 - 0.3 * k
            h2 = t_.ray_cast(Vector((hit.x + (k - 1) * 0.8, y - 9, zc)), Vector((0, 1, 0)), 12)[0]
            if h2:
                L = (2.6, 3.6, 2.0)[k]
                hull('sukno' if x < 0 else 'sukno2', [h2 + Vector((-0.35, -0.12, 0.3)), h2 + Vector((0.35, -0.12, 0.3)), h2 + Vector((-0.4, -0.3, -L * 0.6)),
                                                       h2 + Vector((0.32, -0.26, -L * 0.5)), h2 + Vector((0.12, -0.24, -L)), h2 + Vector((0, 0.1, 0.2))])
    # the hunters' stakes that once closed the way, broken through; the ends stand in the earth in two short arcs
    G = 'pale'
    rr = random.Random(9)
    for s in (-1, 1):
        row = {}
        for k in range(9):
            x = s * (19.0 + k * 2.05)
            y = -66.0 + 0.030 * k * k * 2.0
            if (s, k) in ((-1, 3), (1, 5), (-1, 7)):
                continue
            h = rr.uniform(6.0, 8.6) if k % 3 else rr.uniform(3.0, 4.4)
            lean = rr.uniform(-0.12, 0.12), -0.22 + rr.uniform(-0.1, 0.12)
            stake((x, y, 0), h, 0.55, lean, 2000 + k + (s > 0) * 10)
            row[k] = Vector((x, y, 0)), Vector((*lean, 1))
            solid_cyl(x, y - 0.6, 0.6, -0.4, h * 0.95)
            rock('zwir', (x, y, 0.1), (1.3, 1.1, 0.6), 2040 + k + (s > 0) * 10, 8)
        # the binding rail, still tied across the fronts of the outer stakes, from one to another
        k0, k1 = (5, 8) if s < 0 else (4, 7)
        a, c = (row[k][0] + row[k][1] * z + Vector((0, -0.62, 0)) for k, z in ((k0, 2.7), (k1, 2.5)))
        u = (c - a).normalized() * 0.45
        beam('belki', a - u, c + u, 0.5, 0.4)


def mouth():
    """The den's threshold: bones along the jambs, the moonstone, a heap of torn leaves and pelts in the dark."""
    global G
    G = 'kosci'
    for k, (x, y, z, n) in enumerate(((-7.8, 6.0, 0.1, 7), (7.6, 8.5, 0.1, 6), (-19.5, -8.5, 0, 7), (19.0, -10.5, 0, 6))):
        bone_pile((x, y, z), n, 2100 + k)
    # an old heap of skulls and horns beside each jaw
    for s, seed in ((-1, 3), (1, 4)):
        with place((s * 19.6, -4.8, 0.55), rz=-s * 0.7, rx=0.1):
            elk_skull(1.05, 2600 + seed)
    G = 'ksiezyc'
    crystal_cluster((-18.6, -1.4, 0.0), 1.15, 1403)
    crystal_cluster((19.4, -0.6, 0.0), 1.0, 1404)


def trophies():
    """What the pack tore from the hunters: the banner on its snapped pole, the split shield, spears, the last lantern."""
    global G
    G = 'lupy'
    x, y = -31.0, -19.5
    # a heap of stones holding the pole
    for k in range(6):
        a = k * 1.05
        rock('kamyk' if k % 2 else 'skala3', (x + math.cos(a) * 1.2, y + math.sin(a) * 1.0, 0.35), (0.95, 0.8, 0.75), 2700 + k, 8)
    limb('drewno', (x, y, -0.3), (x + 1.0, y - 0.4, 11.5), 0.32, 0.26, 6)
    for k in range(3):
        limb('drzazga', (x + 1.0, y - 0.4, 11.3), (x + 1.0 + 0.2 * math.cos(k * 2.1), y - 0.4 + 0.2 * math.sin(k * 2.1), 12.4 + 0.4 * k), 0.12, 0.0, 4)
    solid_cyl(x, y, 1.6, -0.3, 1.2)
    # the banner: a cloth nailed along the pole, its fly torn in four tongues by the claws
    top, low = Vector((x + 0.95, y - 0.4, 11.0)), Vector((x + 0.52, y - 0.2, 5.4))
    d = Vector((0.93, -0.36, 0.0))
    q_ = Vector((0.36, 0.93, 0)) * 0.06
    H = [top + (low - top) * (k / 4) for k in range(5)]
    F = [p + d * (2.7 + 0.25 * math.sin(k * 2)) + Vector((0.36, 0.93, 0)) * 0.35 - Vector((0, 0, 0.45)) for k, p in enumerate(H)]
    hull('sukno', [p + q_ for p in (H[0], H[4], F[0], F[4])] + [p - q_ for p in (H[0], H[4], F[0], F[4])])
    for k, L in enumerate((3.4, 1.7, 2.9, 1.0)):
        a, c = F[k] + (F[k + 1] - F[k]) * 0.06, F[k] + (F[k + 1] - F[k]) * 0.88
        e = (a + c) / 2 + d * L - Vector((0.36, 0.93, 0)) * 0.5 - Vector((0, 0, 0.3 + 0.35 * L))
        hull('sukno', [p + q_ * o for p in (a - d * 0.2, c - d * 0.2, e, a + (e - a) * 0.6 + Vector((0, 0, 0.12))) for o in (-1, 1)])
    # the round shield, split along the claws, leaning on the boulder
    with place((-27.6, -18.4, 1.55), rz=-0.25, rx=1.20):
        for k, (u0, u1) in enumerate(((-1.7, -0.62), (-0.46, 0.40), (0.56, 1.7))):
            pts = []
            for u in (u0, (u0 + u1) / 2, u1):
                vv = math.sqrt(max(0.0, 1.75 ** 2 - u * u))
                pts += [(u, vv, 0.0), (u, -vv, 0.0), (u, vv, 0.2), (u, -vv, 0.2)]
            hull('deski' if k % 2 else 'sukno2', pts, mtx((0, 0, 0), (0.05 * (k - 1), 0.12 * (k - 1), 0)))
        cyl('metal', (0, 0, 0.15), 0.5, 0.35, 8, 0.2)
    # spears driven into the ground, one snapped
    for k, (sx, sy, lx, ly, h) in enumerate(((-24.6, -16.8, 0.18, 0.10, 8.4), (28.6, -13.4, -0.16, 0.14, 8.8), (-34.6, -22.6, -0.2, -0.16, 5.4))):
        a = Vector((sx, sy, -0.3))
        t = Vector((sx + lx * h, sy + ly * h, h))
        limb('drewno', a, t, 0.17, 0.15, 5)
        if k < 2:
            u = (t - a).normalized()
            limb('metal', t - u * 0.2, t + u * 0.5, 0.2, 0.42, 4)
            limb('metal', t + u * 0.5, t + u * 2.2, 0.42, 0.0, 4)
        else:
            limb('drzazga', t, t + Vector((0.1, 0.1, 0.9)), 0.12, 0.0, 4)
    # the hunters' last lantern, still burning on the boulder by the jaw
    t_ = surface(['glazy'])
    hit = t_.ray_cast(Vector((-26.0, -14.5, 20)), Vector((0, 0, -1)), 30)[0]
    lantern((-26.0, -14.5, hit.z + 0.55), 0.95)


def tufts():
    """Dry grass and nettles at the feet of the rocks, off the trampled earth."""
    global G
    G = 'trawy'
    rr = random.Random(404)
    spots = [(c[0], c[1], c[2]) for c in ((-26, -14, 4.2), (-31, -10, 5.6), (27, -9, 4), (-47, -55, 5.6), (43, -60, 5), (35, -15, 4.4), (-43, -34, 7), (56, -50, 6),
                                          (-13.6, -68, 5.2), (13.2, -68, 5.2), (36, -40, 5), (47, -39, 14), (-33, -69, 8), (33, -57, 8), (62, -40, 5), (-36, -26, 3), (50, -22, 4.5))]
    n = 0
    while n < 150:
        x0, y0, r = rr.choice(spots)
        a = rr.uniform(0, math.tau)
        x, y = x0 + r * math.cos(a) * rr.uniform(0.85, 1.25), y0 + r * math.sin(a) * rr.uniform(0.85, 1.25)
        if worn(x, y) > -1.0 or y > yface(x) - 2:
            continue
        n += 1
        for k in range(4):
            b = a + k * 1.7 + rr.uniform(-0.4, 0.4)
            h = rr.uniform(1.0, 2.3)
            p = Vector((x + 0.25 * math.cos(b), y + 0.25 * math.sin(b), -0.2))
            t = p + Vector((math.cos(b) * h * 0.4, math.sin(b) * h * 0.4, h))
            u = Vector((-math.sin(b), math.cos(b), 0)) * 0.16
            w = Vector((math.cos(b), math.sin(b), 0)) * 0.12
            for q in ((p - u, p + u, t), (p + u, p - w, t), (p - w, p - u, t)):
                poly('zdzblo' if k % 2 else 'zdzblo2', q)


def build_scene():
    cliff()
    head()
    trees_and_roots()
    curtains()
    forecourt()
    ledge()
    elk()
    menhir()
    way_in()
    mouth()
    trophies()
    tufts()


# ---------------------------------------------------------------- render-only context
FIGS = [(-2.5, -84.0, 0.2), (0.5, -34.0, 0.3), (-15.0, -45.0, -0.9)]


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
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.85'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.64, 0.45)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(64), 0, math.radians(-128)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 2.6
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(48), 0, math.radians(24)), 'XYZ')   # the moon over the way in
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
        ((-9.0, -132.0, 13.0), (1.0, 0.0, 31.0), 25, 'PERSP'),         # (1) the road's end: the den between the clawed trunks
        ((-3.0, -50.0, 8.5), (6.0, 0.0, 14.5), 19, 'PERSP'),           # (2) in the yard, before the maw
        ((12.0, -58.0, 9.0), (-34.0, -22.0, 10.0), 21, 'PERSP'),       # (3) the Alpha's place under the howling ledge
        ((26.0, -128.0, 92.0), (0.0, -22.0, 12.0), 26, 'PERSP'),       # (4) from above
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%d.png' % (VER, i))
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
