"""Gawra Czarnych Niedźwiedzi v01 (swiat.gawra-czarnych): the Black Bears' Hollow of Mroczny Bór (duskwood_bearhollow,
lvl 21-27), the home of the black bears at the dead end of the gorge.

A deep forest gully (floor 0, banks 15 studs, open to the front, -Y). Across it lies a colossal fallen ancient tree,
its trunk 15-18 thick, walkable along the mossy top (z 28-30); the upturned root plate stands like a wall ~50 high over
the main den dug in the hollow beneath it. Two more dens lie under living giants with exposed root cages (left bank at
the floor, right bank on a ledge at 8), a small one at the back left at 4. Earth ramps join the ledges: right (0 -> 8 ->
15 -> 21 -> 27, onto the trunk) and left (0 -> 7 -> 11 -> 16 -> 20, the lookout). Mossy slabs, clawed trunks, scratching
posts, heaps of leaves and branches, cones, berries, clean old bones, a hunter's abandoned high seat with a ladder and
a dropped lantern still glowing, blue-green glowing mushrooms, ferns, dark spruces round the rim. The plaza r 14 round
(-2, -26) and the way (0, -48) -> (0, -66) stay flat and empty.

Units: 1 Blender unit = 1 stud. Origin = the middle of the gully's floor at ground level; the approach from -Y. Blender
Z up, the GLB is Y up (game x, z, -y). One object per element group (gawra_<group>), own material slots, object origin =
bottom centre; the 1-stud marker `world_bear_hollow_01__ref` at the origin.

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 50] [--out dir] [--dbg cams]

Renders (Cycles, 1 thread): _1 3/4 from above (front left), _2 from the front right along the trunk, _3 the main den from
the plaza, _4 player eye on the approach. The context ground is the game's own terrain (Logic/RegionTerrain, sampled at
the suggested placement); the mist is a render-only haze in the materials. Montage: python3 montage.py v01 "<tris>"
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
REF = 'world_bear_hollow_01'
PREFIX = 'gawra_'

PAL = {
    # dark upland forest floor
    'sciolka': '#4A3D30', 'sciolka2': '#54463A', 'ziemia': '#3B3029', 'ziemia2': '#463930', 'ciemny': '#17171A',
    'sciezka': '#5C4C3C', 'mech': '#3E5C40', 'mech2': '#4B6B45', 'mech3': '#304A38', 'trawa': '#3D5442',
    # slate
    'skala': '#4E565E', 'skala2': '#434A52', 'skala3': '#5B646B', 'skala_c': '#363C44',
    # wood
    'kora': '#54443A', 'kora2': '#43362F', 'kora_z': '#33291F', 'kora_s': '#77695C', 'drewno_j': '#C2AA88', 'prochno': '#2A2019', 'korzen': '#6B5949', 'korzen2': '#594A3E',
    'igly': '#1E3B33', 'igly2': '#284A3D', 'igly3': '#182F2B', 'lisc': '#2B4B42', 'lisc2': '#35594A', 'lisc3': '#213C37',
    'paproc': '#4A7A5C', 'paproc2': '#3A6650',
    # beds, berries, cones
    'liscie': '#80643E', 'liscie2': '#644A30', 'liscie3': '#96793F', 'jagoda': '#4C5AB0', 'jagoda2': '#6A5596',
    'szyszka': '#6B4C34', 'huba': '#B98A55',
    # mushrooms, lantern, seat
    'grzyb': '#3FE0CC', 'grzyb2': '#7FF0DA', 'trzon': '#9CB8AE', 'ogien': '#FFB35C', 'metal': '#2E2D30',
    'deska': '#6E5D4C', 'deska2': '#5B4B3D', 'skora': '#5E4632',
    'kosc': '#D9D3C4', 'kosc2': '#BFB8A6', 'oczodol': '#231F1D',
}
EMIT = {'grzyb': 1.5, 'grzyb2': 2.2, 'ogien': 5.0}
ROUGH = {'grzyb': 0.4, 'grzyb2': 0.4, 'ogien': 0.4, 'metal': 0.5}
METAL = {'metal': 0.4}
CTX = {'c_g1': '#33473A', 'c_g2': '#3A4C3C', 'c_g3': '#40392F', 'c_cliff': '#3C434B', 'c_road': '#51443A', 'c_pine': '#1B352F',
       'c_pine2': '#234238', 'c_far': '#3A465E', 'c_far2': '#313C54', 'c_man': '#51618C', 'c_trunk': '#2C2320',
       'c_bear': '#1D1B1E', 'c_bear2': '#6A5038', 'c_nos': '#0E0D0E'}
ALLPAL = dict(PAL, **CTX)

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





def face(m, pts, out):
    """One polygon turned so that its normal points along `out` (local)."""
    v = [Vector(p) for p in pts]
    nrm = Vector((0, 0, 0))
    for i in range(len(v)):
        a, b_ = v[i], v[(i + 1) % len(v)]
        nrm += a.cross(b_)
    poly(m, pts if nrm.dot(Vector(out)) >= 0 else list(reversed(pts)))


# ---------------------------------------------------------------- layout
# the edge of the gully's floor, counter-clockwise from the front right
FLOOR = [(19, -72), (18, -50), (23, -38), (27, -24), (29, -8), (30, 8), (29, 24), (24, 38), (14, 47), (0, 49), (-14, 44),
         (-25, 32), (-28, 14), (-29, -2), (-28, -20), (-25, -36), (-19, -50), (-19, -72)]
PLAZA = (-2.0, -26.0, 14.0)
GATE, DOOR = (0.0, -48.0), (0.0, -66.0)
PHI = math.radians(40)                      # the fallen giant's direction, root plate -> crown
FT = (-14.0, 7.0)                           # the root plate's foot
FL = 72.0
UX, UY = math.cos(PHI), math.sin(PHI)
DEN_A = (-35.5, -9.0, 0.0)                  # under the left giant, at the floor
DEN_B = (43.0, -20.0, 8.0)                  # under the right giant, on the ledge
DEN_C = (-22.0, 45.0, 4.0)                  # back left
# flat shelves: x, y, r, z, blend
FLATS = [(DEN_A[0] + 1, DEN_A[1], 6.6, 0.0, 2.6), (DEN_B[0] - 3, DEN_B[1], 10.0, 8.0, 3.0), (DEN_C[0] + 1.5, DEN_C[1] - 2, 6.5, 4.0, 3.0),
         (-46, -22, 7.5, 11.0, 5.0), (-50, 22, 9.0, 20.0, 6.0), (45, 14, 6.0, 15.0, 4.0), (48, 34, 7.5, 21.0, 5.0), (41, -43, 7.0, 15.5, 4.0),
         (45, 54, 7.0, 25.0, 6.0)]
# walkable earth ramps: half width, points (x, y, z)
RAMPS = [(3.6, [(21, -43, 0.0), (28, -33, 4.0), (33, -22, 8.0)]),
         (3.4, [(35.2, -11.5, 8.0), (39.5, 1, 11.6), (45, 14, 15.0)]),
         (3.4, [(45, 14, 15.0), (50, 24, 18.2), (48, 34, 21.0)]),
         (3.4, [(48, 34, 21.0), (45.5, 43.5, 25.0), (36.6, 49.4, 28.3)]),
         (3.4, [(-20, -44, 0.0), (-30, -37, 4.4), (-39, -28, 8.6), (-46, -22, 11.0)]),
         (3.4, [(-46, -22, 11.0), (-54, -8, 15.4), (-53, 8, 18.0), (-50, 22, 20.0)]),
         (3.2, [(-9, 31, 0.0), (-15, 38, 2.6), (-20, 43, 4.0)])]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def seg_d(px, py, a, b_):
    ax, ay, bx, by = a[0], a[1], b_[0], b_[1]
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay)), t


def bank_d(x, y):
    """Distance to the floor's edge: < 0 on the gully's floor."""
    d = min(seg_d(x, y, FLOOR[i], FLOOR[(i + 1) % len(FLOOR)])[0] for i in range(len(FLOOR)))
    ins = False
    for i in range(len(FLOOR)):
        (x0, y0), (x1, y1) = FLOOR[i], FLOOR[(i + 1) % len(FLOOR)]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            ins = not ins
    return -d if ins else d


def edge_r(a):
    """The model's outline from (0, 1)."""
    c, s = abs(math.cos(a)), abs(math.sin(a))
    base = (c ** 3.2 + s ** 3.2) ** (-1 / 3.2)
    return base * (65.5 + 1.8 * math.sin(3 * a + 1.0) + 1.2 * math.sin(7 * a))


def edge_k(x, y):
    return math.hypot(x, y - 1) / edge_r(math.atan2(y - 1, x))


def way_free(x, y, pad=0.0):
    return math.hypot(x - PLAZA[0], y - PLAZA[1]) < PLAZA[2] + pad or (abs(x) < 6 + pad and y < -30)


def ramp_d(x, y):
    return min((seg_d(x, y, P[i], P[i + 1])[0] - hw) for hw, P in RAMPS for i in range(len(P) - 1))


def trunk_local(x, y):
    dx, dy = x - FT[0], y - FT[1]
    return dx * UX + dy * UY, -dx * UY + dy * UX


def ground_z(x, y):
    d = bank_d(x, y)
    n = math.sin(x * 0.31 + 1.3) * math.cos(y * 0.27) + 0.5 * math.sin(x * 0.7 + y * 0.5)
    if d < 0:
        z = 0.0 if way_free(x, y, 2.5) or y < -44 else 0.22 * n * smooth(-d / 5)
    else:
        k = edge_k(x, y)
        hills = 8.0 * smooth((y - 4) / 34) + 4.0 * smooth((abs(x) - 40) / 16) + 1.1 * n
        z = (15.4 + hills * (1 - smooth((k - 0.8) / 0.2))) * smooth(d / 8.5)
    for cx, cy, r, h, bl in FLATS:
        q = math.hypot(x - cx, y - cy)
        if q < r + bl:
            z += (h - z) * (1 - smooth((q - r) / bl))
    best = None
    for hw, P in RAMPS:
        for i in range(len(P) - 1):
            q, t = seg_d(x, y, P[i], P[i + 1])
            if best is None or q - hw < best[0]:
                best = (q - hw, P[i][2] + (P[i + 1][2] - P[i][2]) * t)
    if best[0] < 4.0:
        z += (best[1] - z) * (1 - smooth(best[0] / 4.0))
    return z


def root(pts, r0, r1, m='kora', n=5):
    k = len(pts) - 1
    for i in range(k):
        a, b_ = r0 + (r1 - r0) * i / k, r0 + (r1 - r0) * (i + 1) / k
        limb(m, pts[i], pts[i + 1], a, b_, n)


def spruce(x, y, z, h, seed, dead=False):
    rr = random.Random(seed)
    lx, ly = rr.uniform(-0.03, 0.03) * h, rr.uniform(-0.03, 0.03) * h
    limb('kora2', (x, y, z - 1.0), (x + lx * 0.4, y + ly * 0.4, z + h * 0.42), 0.045 * h, 0.028 * h, 6)
    n = 5
    for i in range(n):
        t = i / n
        zb = z + h * (0.17 + 0.72 * t)
        r = h * 0.225 * (1 - t * 0.80)
        hh = h * (0.29 - 0.05 * t)
        cx, cy = x + lx * (0.3 + t), y + ly * (0.3 + t)
        a0 = rr.uniform(0, 1)
        pts = []
        for k in range(7):
            a = a0 + math.tau * k / 7
            rk = r * rr.uniform(0.82, 1.14)
            pts.append((cx + rk * math.cos(a), cy + rk * math.sin(a), zb - rr.uniform(0, 0.03) * h))
        pts.append((cx + lx * 0.1, cy + ly * 0.1, zb + hh))
        hull(('igly', 'igly2', 'igly3')[(i + seed) % 3], pts)


def gouges(x, y, r, z, a0, seed, n=4, L=3.0):
    """A bear's claw marks on a round trunk: `n` parallel slanting slashes of bare pale wood."""
    for k in range(n):
        pts = []
        for t in (0.0, 0.5, 1.0):
            a = a0 + k * 0.62 / r + 0.35 * t / r
            w = (0.03, 0.115, 0.03)[int(t * 2)]
            for da in (-w, w):
                for dr in (-0.2 * r, -0.03 * r):
                    pts.append((x + (r + dr) * math.cos(a + da / r), y + (r + dr) * math.sin(a + da / r), z - L * t + 0.25 * k))
        hull('drewno_j', pts)


def berry_bush(x, y, s, seed):
    rr = random.Random(seed)
    z = ground_z(x, y)
    parts = []
    for k in range(3):
        a = seed + k * 2.1
        c = (x + math.cos(a) * s * 0.62 * (k > 0), y + math.sin(a) * s * 0.62 * (k > 0), z + s * (0.62 if k == 0 else 0.46))
        r = s * (0.95 if k == 0 else 0.7)
        rock(('lisc3', 'lisc', 'mech3')[k], c, (r, r, r * 0.85), seed * 5 + k, 13)
        parts.append((c, r))
    for k in range(9):
        c, r = parts[k % 3]
        a, el = rr.uniform(0, math.tau), rr.uniform(0.05, 1.2)
        q = Vector(c) + Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el) * 0.85)) * r * 0.86
        t = rr.uniform(0.17, 0.25) * min(1.4, s / 1.6)
        hull('jagoda' if k % 3 else 'jagoda2', [q + Vector(v) * t for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])


# ---------------------------------------------------------------- the ground
def ground():
    global G
    st = 3.3
    N = 23
    rr = random.Random(3)
    V = {}
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            x, y = i * st, j * st + 1
            k = edge_k(x, y) if (i or j) else 0
            jx = 0 if k > 0.93 else rr.uniform(-0.5, 0.5)
            jy = 0 if k > 0.93 else rr.uniform(-0.5, 0.5)
            x, y = x + jx, y + jy
            V[i, j] = (x, y, k)

    def snap(p):
        x, y, k = p
        if k > 1:
            x, y = x / k, 1 + (y - 1) / k
        return (x, y, ground_z(x, y))

    def mat(q):
        x, y, z = (sum(p[a] for p in q) / 3 for a in range(3))
        sl = max(p[2] for p in q) - min(p[2] for p in q)
        for cx, cy, cz in (DEN_A, DEN_B, DEN_C):
            if math.hypot(x - cx, y - cy) < 6.8 and z < cz + 6:
                return 'ziemia'
        s, w = trunk_local(x, y)
        if -1 < s < 17 and abs(w) < 8:
            return 'ziemia'
        rd = ramp_d(x, y)
        if rd < -0.7:
            return 'sciezka'
        if abs(x) < 4.0 + 1.2 * math.sin(y * 0.4) and y < -36:
            return 'sciezka'
        if sl > 3.6:
            return rr.choice(('ziemia', 'ziemia2', 'ziemia2', 'mech3'))
        nn = math.sin(x * 0.16 + 2) * math.cos(y * 0.13 + 1) + 0.6 * math.sin(x * 0.33 - y * 0.29) + rr.uniform(-0.35, 0.35)
        if bank_d(x, y) < 0:
            return 'mech' if nn > 0.62 else ('trawa' if nn > 0.2 else ('sciolka' if nn > -0.45 else 'sciolka2'))
        return 'mech' if nn > 0.35 else ('mech2' if nn > 0.0 else ('trawa' if nn > -0.4 else 'sciolka'))
    rim = []
    for i in range(-N, N):
        for j in range(-N, N):
            c = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            if sum(p[2] > 1 for p in c) > 3:
                continue
            q = [snap(p) for p in c]
            G = 'grunt_p' if j < 0 else 'grunt_t'
            tr = ((0, 1, 2), (0, 2, 3)) if abs(q[0][2] - q[2][2]) < abs(q[1][2] - q[3][2]) else ((0, 1, 3), (1, 2, 3))
            for t in tr:
                p3 = [q[a] for a in t]
                ar = abs((p3[1][0] - p3[0][0]) * (p3[2][1] - p3[0][1]) - (p3[2][0] - p3[0][0]) * (p3[1][1] - p3[0][1]))
                if ar > 0.02:
                    face(mat(p3), p3, (0, 0, 1))
    # a skirt going down into the terrain
    G = 'grunt_t'
    n = 96
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        P = []
        for a in (a0, a1):
            r = edge_r(a)
            P.append((r * math.cos(a), 1 + r * math.sin(a)))
        z = [ground_z(*p) + 0.05 for p in P]
        face('ziemia', [(*P[0], z[0]), (*P[1], z[1]), (*P[1], min(z[1] - 4, 9)), (*P[0], min(z[0] - 4, 9))], (math.cos(a0), math.sin(a0), 0))


# ---------------------------------------------------------------- mossy slabs and crags
def slab(x, y, z, L, W, H, rz, seed, moss=True):
    """A blocky slate slab: irregular hexagon with a tilted flat top at z, a moss cap."""
    rr = random.Random(seed)
    prof = [(-1, -0.55), (-0.45, -1), (0.6, -0.95), (1, -0.35), (0.92, 0.6), (0.2, 1), (-0.8, 0.8)]
    P = [(px * L / 2 * rr.uniform(0.88, 1.1), py * W / 2 * rr.uniform(0.88, 1.1)) for px, py in prof]
    tl = rr.uniform(-0.05, 0.05)
    with place((x, y, z), rz=rz):
        m = ('skala', 'skala2', 'skala3')[seed % 3]
        hull(m, [(px * 1.04, py * 1.06, -H) for px, py in P] + [(px * 1.02, py * 1.02, -0.5 + tl * px) for px, py in P] +
             [(px * 0.9, py * 0.88, tl * px) for px, py in P])
        if moss:
            hull(('mech', 'mech2', 'mech3')[seed % 3], [(px * 0.95, py * 0.93, tl * px - 0.25) for px, py in P] + [(px * 0.8, py * 0.76, tl * px + 0.38) for px, py in P])


def crag(x, y, z, L, W, H, rz, seed):
    """A weathered rock tower: a tapering broken main block with a sloping top, two lower shoulders, moss on each."""
    rr = random.Random(seed)
    with place((x, y, z), rz=rz):
        for k in range(3):
            if k == 0:
                cx, cy, ll, ww, top = 0, 0, L, W, 0.0
            else:
                a = rr.uniform(0, 1.2) + math.pi * k
                cx, cy, ll, ww, top = math.cos(a) * L * 0.42, math.sin(a) * W * 0.42, L * rr.uniform(0.6, 0.75), W * rr.uniform(0.55, 0.75), -H * rr.uniform(0.22, 0.5)
            A = [math.tau * i / 7 + rr.uniform(-0.28, 0.28) for i in range(7)]
            tx, ty = rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2)
            lx, ly = rr.uniform(-0.1, 0.1) * L, rr.uniform(-0.1, 0.1) * W

            def ring(q, zz, tilt=0.0):
                return [(cx + lx * q + ll / 2 * q * math.cos(a) * j, cy + ly * q + ww / 2 * q * math.sin(a) * j, zz + tilt * (tx * ll * math.cos(a) + ty * ww * math.sin(a))) for a, j in zip(A, J)]
            J = [rr.uniform(0.86, 1.14) for _ in A]
            t = ring(0.72, top, 1.0)
            hull(('skala', 'skala2', 'skala3')[(seed + k) % 3], ring(1.28, -H) + ring(1.02, top - (H + top) * 0.38, 1.6) + t)
            hull(('mech', 'mech2', 'mech3')[(seed + k) % 3], [(px, py, pz - 0.5) for px, py, pz in ring(0.76, top, 1.0)] + [(px, py, pz + 0.5) for px, py, pz in ring(0.56, top, 1.0)])


def rocks():
    global G
    G = 'skaly'
    rr = random.Random(17)
    # strata breaking out of the banks: pairs of slabs along the gully's edge, ramps and dens left open
    n = 0
    for i in range(len(FLOOR)):
        a, b_ = Vector(FLOOR[i]), Vector(FLOOR[(i + 1) % len(FLOOR)])
        L = (b_ - a).length
        if i == len(FLOOR) - 1:
            continue
        for k in range(max(1, int(L / 8.5))):
            t = (k + 0.5) / max(1, int(L / 8.5))
            p = a + (b_ - a) * t
            u = (b_ - a).normalized()
            o = Vector((u.y, -u.x))              # outward (the loop runs counter-clockwise)
            rz = math.atan2(u.y, u.x)
            for off, z, ll, ww, hh in ((2.2, 4.6, 8.5, 5.5, 6.2), (5.6, 10.0, 7.5, 5.0, 7.0), (9.0, 15.6, 8.0, 5.5, 6.5)):
                n += 1
                off += rr.uniform(-0.7, 0.7)
                q = p + o * off + u * rr.uniform(-1.5, 1.5)
                zz = z + rr.uniform(-1.0, 1.3)
                s, w = trunk_local(q.x, q.y)
                if rr.random() < 0.24 or q.y < -62 or ramp_d(q.x, q.y) < 4.2 or (abs(w) < 11 and s > -4 and zz > 9):
                    continue
                if any(math.hypot(q.x - d[0], q.y - d[1]) < 12.5 for d in (DEN_A, DEN_B, DEN_C)):
                    continue
                if zz - ground_z(q.x, q.y) > 3.0:
                    continue
                slab(q.x, q.y, zz, ll * rr.uniform(0.85, 1.25), ww * rr.uniform(0.9, 1.2), hh, rz + rr.uniform(-0.25, 0.25), 200 + n)
    # crags: the lookout on the left, the back wall, the right shoulder
    G = 'turnie'
    for i, (x, y, z, L, W, H, rz) in enumerate((
            (-58.5, 20, 27, 9, 14, 22, 0.2), (-55, 33, 41, 11, 11, 34, 0.5), (-47, 38, 26, 10, 9, 20, -0.3), (-59, 39, 24, 9, 10, 18, 0.2),
            (-5, 57, 31, 13, 9, 28, 0.1), (5, 60, 40, 13, 9, 34, -0.2), (-12, 60, 21, 10, 8, 18, 0.3), (17, 60.5, 22, 9, 7, 16, 0.4),
            (57.5, 30, 28, 9, 12, 20, 0.1), (59, 19, 22, 8, 10, 16, -0.2), (57, 42, 39, 9, 10, 30, 0.4), (55, 53, 27, 9, 9, 18, 0.7),
            (-34, -55, 11, 10, 8, 12, 0.7), (-28, -57, 16, 9, 8, 18, 0.5), (-37, -52, 19, 9, 9, 16, 0.2), (28, -57, 12, 9, 8, 14, -0.6),
            (59, -20, 23, 9, 11, 14, 0.2), (-60, -30, 22, 8, 11, 14, 0.1))):
        crag(x, y, z, L, W, H, rz, 401 + i)
    for i, (x, y, r) in enumerate(((22, -17, 2.2), (-22, 22, 2.6), (12, 40, 2.8), (24, 12, 2.4), (-26.5, -30.5, 1.9), (24.5, 27, 3.0), (3, 44, 2.0), (17, -36, 1.4))):
        z = ground_z(x, y)
        rock(('skala', 'skala3', 'skala2')[i % 3], (x, y, z + r * 0.25), (r, r * 0.9, r * 0.8), 460 + i, 12)
        rock('mech2' if i % 2 else 'mech', (x, y, z + r * 0.75), (r * 0.7, r * 0.62, r * 0.36), 480 + i, 10)


# ---------------------------------------------------------------- trees
def tube(path, radii, n, seed, mats=('kora', 'kora2', 'kora_z'), ridge=0.09, squash=0.0):
    """A ribbed trunk: rings of 2n points, every other one pulled in; flat-shaded bark strips."""
    rr = random.Random(seed)
    P = [Vector(p) for p in path]
    pr = [(1 + rr.uniform(-ridge, ridge)) * (1.0 if k % 2 else 1 - ridge * 1.7) for k in range(2 * n)]
    ring = []
    side = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if side is None:
            side = d.orthogonal().normalized()
        side = (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        out = []
        for k in range(2 * n):
            a = math.tau * k / (2 * n) + 0.05 * i
            r = radii[i] * pr[k] * (1 + rr.uniform(-0.03, 0.03))
            q = p + side * r * math.cos(a) + up * r * math.sin(a)
            if squash and q.z > p.z + radii[i] * squash:
                q.z = p.z + radii[i] * squash
            out.append(q)
        ring.append(out)
    for i in range(len(P) - 1):
        for k in range(2 * n):
            j = (k + 1) % (2 * n)
            c = (P[i] + P[i + 1]) / 2
            q = [ring[i][k], ring[i][j], ring[i + 1][j], ring[i + 1][k]]
            m = mats[2] if k % 2 == 0 and rr.random() < 0.55 else mats[rr.randrange(2)]
            face(m, q, sum(q, Vector()) / 4 - c)
    return ring


def boss(x, y, z, r, seed, m='lisc'):
    """A drooping dark canopy pad."""
    rr = random.Random(seed)
    pts = []
    for k in range(8):
        a = math.tau * k / 8 + rr.uniform(-0.2, 0.2)
        q = r * rr.uniform(0.85, 1.12)
        pts.append((x + q * math.cos(a), y + q * math.sin(a), z - r * rr.uniform(0.22, 0.42)))
        pts.append((x + 0.62 * q * math.cos(a + 0.3), y + 0.62 * q * math.sin(a + 0.3), z + r * rr.uniform(0.16, 0.26)))
    pts.append((x, y, z + r * 0.42))
    pts.append((x, y, z - r * 0.5))
    hull(m, pts)


def giant(den, zb, h, r, face_a, seed, rd=8.2, lean=(0, 0), bed=True):
    """A living giant standing on its exposed roots over a den: `zb` the trunk's start, `face_a` the open side."""
    rr = random.Random(seed)
    x, y, zd = den
    p = [Vector((x, y, zb - 1.5)), Vector((x, y, zb + 4)), Vector((x + lean[0] * 0.3, y + lean[1] * 0.3, zb + h * 0.3)),
         Vector((x + lean[0] * 0.8, y + lean[1] * 0.8, zb + h * 0.6)), Vector((x + lean[0], y + lean[1], zb + h * 0.88))]
    tube(p, [r * 1.55, r * 1.05, r * 0.86, r * 0.6, r * 0.22], 7, seed)
    # the earth its roots still hold: the den's roof
    pts = []
    for k in range(10):
        a = math.tau * k / 10
        q = rd * rr.uniform(0.74, 0.9)
        pts += [(x + q * math.cos(a), y + q * math.sin(a), zb - 1.2 + rr.uniform(-0.5, 0.3)), (x + q * 0.7 * math.cos(a), y + q * 0.7 * math.sin(a), zb - 3.0)]
    hull('ziemia2', pts + [(x, y, zb + 1.4)])
    hull('mech', [(x + rd * 0.66 * math.cos(math.tau * k / 9), y + rd * 0.66 * math.sin(math.tau * k / 9), zb - 0.7) for k in range(9)] + [(x, y, zb + 2.0)])
    # roots: arching out of the flare, down to the ground; a gap at the open side
    n = 13
    for k in range(n):
        a = face_a + 0.42 + (math.tau - 0.84) * k / (n - 1)
        ca, sa = math.cos(a), math.sin(a)
        rf = rd * rr.uniform(0.98, 1.22)
        fx, fy = x + ca * rf, y + sa * rf
        fz = min(ground_z(fx, fy), zb - 1)
        tw = rr.uniform(-0.22, 0.22)
        w = rr.uniform(0.75, 1.25) if k not in (0, n - 1) else 1.4
        root([(x + ca * r * 0.7, y + sa * r * 0.7, zb + 5.0 * rr.uniform(0.8, 1.2)), (x + math.cos(a + tw) * rd * 0.62, y + math.sin(a + tw) * rd * 0.62, zb + 1.3),
              (x + ca * rd * 0.98, y + sa * rd * 0.98, (zb + fz) / 2 + 0.8), (fx, fy, fz - 0.6)], 1.25 * w, 0.42 * w, 'korzen2' if k % 3 else 'korzen', 5)
        if k % 2 == 0:
            root([(x + ca * rd * 0.98, y + sa * rd * 0.98, (zb + fz) / 2 + 0.8), (x + math.cos(a + 0.3) * rf * 0.98, y + math.sin(a + 0.3) * rf * 0.98, max(fz, ground_z(x + math.cos(a + 0.3) * rf, y + math.sin(a + 0.3) * rf)) - 0.4)], 0.5, 0.2, 'kora_z', 4)
    # boughs and dark pads of leaves
    top = Vector((x + lean[0], y + lean[1], zb + h * 0.9))
    boss(top.x, top.y, top.z + h * 0.06, h * 0.17, seed + 50, 'lisc2')
    for k in range(7):
        t = 0.52 + 0.052 * k
        a = seed + k * 2.4
        q0 = Vector((x + lean[0] * t, y + lean[1] * t, zb + h * t))
        L = h * (0.27 - 0.018 * k)
        q1 = q0 + Vector((math.cos(a) * L * 0.55, math.sin(a) * L * 0.55, L * 0.12))
        q2 = q0 + Vector((math.cos(a) * L, math.sin(a) * L, L * 0.34))
        root([q0, q1, q2], r * 0.36, r * 0.12, 'kora2', 5)
        boss(q2.x, q2.y, q2.z, h * (0.14 - 0.006 * k), seed * 3 + k, ('lisc', 'lisc3', 'lisc2')[k % 3])
        if k < 6:
            boss(q1.x + math.cos(a + 1.3) * 5.5, q1.y + math.sin(a + 1.3) * 5.5, q1.z + 4.5, h * 0.095, seed * 5 + k, ('lisc3', 'lisc2', 'lisc')[k % 3])
    # two dead lower stubs
    for k in range(2):
        a = seed * 1.7 + 2.2 * k
        q0 = Vector((x, y, zb + h * (0.3 + 0.1 * k)))
        limb('kora_s', q0, q0 + Vector((math.cos(a) * r * 2.3, math.sin(a) * r * 2.3, 2.4)), r * 0.2, 0.12, 5)


def fallen():
    """The fallen giant: local +X along the trunk from the root plate (x 0) to the broken crown."""
    global G
    rr = random.Random(77)
    zc = 21.6
    with place((FT[0], FT[1], 0), rz=PHI):
        G = 'pien'
        S = [(-1.0, 0, 11.4), (3.5, 0.2, 10.4), (9, 0.5, 9.2), (18, 0.9, 8.8), (28, 0.7, 8.5), (39, 0.0, 8.2), (50, -0.6, 7.8), (60, -0.5, 7.4), (68, 0, 7.0)]
        ring = tube([(s, w, zc + (0.7 if s < 5 else 0)) for s, w, r in S], [r for _, _, r in S], 11, 7, ridge=0.055, squash=0.86)
        # rotten heart and long splinters at the break
        for k in range(9):
            a = math.tau * k / 9
            ca, sa = math.cos(a), math.sin(a)
            hull('drewno_j' if k % 3 == 0 else 'kora_s', [(67.6, q * 6.6 * math.cos(a + da), zc + min(5.8, q * 6.6 * math.sin(a + da))) for q in (0.5, 0.96) for da in (-0.32, 0.32)] +
                 [(67 + rr.uniform(3.0, 6.5), 5.2 * ca, zc + min(4.8, 5.2 * sa))])
        hull('prochno', [(69, 5 * math.cos(t), zc + 5 * math.sin(t)) for t in [i * math.tau / 8 for i in range(8)]] + [(67, 0, zc)])
        # the moss carpet of the top (the walk), broken into pads
        x0 = 7.0
        while x0 < 62:
            L = rr.uniform(6.0, 9.0)
            zt = zc + 0.86 * (9.2 - (x0 - 9) * 0.031)
            wl, wr = rr.uniform(3.2, 5.6), rr.uniform(3.2, 5.6)
            sk = rr.uniform(-1.6, 1.6)
            P = [(x0 - 0.5, -wl * 0.6), (x0 + L * 0.35, -wl), (x0 + L * 0.8, -wl * 0.85), (x0 + L + 0.8, -wl * 0.2), (x0 + L + 0.3, wr * 0.55), (x0 + L * 0.6, wr), (x0 + L * 0.15, wr * 0.8)]
            hull(('mech', 'mech2', 'mech3')[rr.randrange(3)], [(px + sk * py / 5, py, zt - 0.25 - 0.11 * abs(py)) for px, py in P] +
                 [(x0 + L / 2 + (px + sk * py / 5 - x0 - L / 2) * 0.8, py * 0.66, zt + 0.32) for px, py in P])
            x0 += L * 0.88
        # tongues of moss down the sides, brackets
        for k in range(12):
            s = 10 + k * 4.5 + rr.uniform(-1, 1)
            sd = -1 if k % 2 else 1
            r = 9.2 - (s - 9) * 0.031
            L = rr.uniform(3.5, 8.0)
            pts = []
            for q, ww in ((0, 1.7), (0.55, 1.3), (1, 0.25)):
                a = 0.72 + q * L / r
                for sx in (-1, 1):
                    for dr in (-0.3, 0.42 * (1 - 0.5 * q)):
                        pts.append((s + sx * ww, sd * (r + dr) * math.sin(a), zc + (r + dr) * math.cos(a)))
            hull('mech3' if k % 3 else 'mech', pts)
        for k in range(9):
            s = 14 + (k % 3) * 1.3 + (k // 3) * 17
            sd = -1
            a = 1.15 + 0.32 * (k % 3)
            r = 9.0 - (s - 9) * 0.031
            with place((s, sd * r * math.sin(a), zc + r * math.cos(a))):
                hull('huba', [(1.5 * math.cos(t), sd * abs(1.7 * math.sin(t)) + 0.3 * -sd, 0) for t in [i * math.pi / 5 for i in range(6)]] + [(0.9 * math.cos(t), sd * 0.8 * math.sin(t), 0.55) for t in [i * math.pi / 4 for i in range(5)]] + [(0, -sd * 0.6, -0.5)])
        # broken boughs: stubs along the trunk, the great limbs of the crown
        G = 'konary'
        for s, a, L, r in ((27, 0.95, 13, 1.7), (36, -1.0, 11, 1.6), (52, 0.7, 14, 1.6), (46, -1.05, 12, 1.5)):
            rs = 8.4
            q0 = Vector((s, math.sin(a) * rs * 0.6, zc + math.cos(a) * rs * 0.6))
            q1 = q0 + Vector((L * 0.3, math.sin(a) * L * 0.55, L * 0.55))
            q2 = q1 + Vector((L * 0.35, math.sin(a) * L * 0.25, L * 0.42))
            root([q0, q1, q2], r, r * 0.42, 'kora', 6)
            for t, dx, dz in ((0.6, 0.5, 0.2), (0.9, -0.2, 0.5)):
                b0 = q1 + (q2 - q1) * t
                limb('kora_s', b0, b0 + Vector((dx * 5, math.sin(a) * 4.0, dz * 7 + 1)), r * 0.3, 0.1, 4)
        for ay, az, L in ((0.62, 0.42, 9), (0.95, 0.8, 10)):
            q0 = Vector((64, ay * 5, zc + 2))
            q1 = q0 + Vector((L * 0.32, ay * L * 0.8, az * L * 0.8))
            q2 = q1 + Vector((L * 0.25, ay * L * 0.35, az * L * 0.95))
            root([q0, q1, q2], 2.1, 0.7, 'kora2', 6)
            limb('kora_s', q1, q1 + Vector((1, ay * 9, 1.5)), 0.7, 0.15, 5)
            limb('kora_s', q2, q2 + Vector((-2, ay * 3, 5)), 0.5, 0.1, 4)

        # ---- the root plate: a wall of earth, stones and roots, an arched hollow in its foot
        G = 'bryla'
        R0 = 22.5
        W = 3.4
        n = 13
        for i in range(n):
            w = (i - (n - 1) / 2) * W
            half = math.sqrt(max(4.0, R0 * R0 - w * w)) * rr.uniform(0.92, 1.07)
            zt, z0 = 22 + half, max(-0.8, 22 - half)
            if abs(w) < 10.5:
                z0 = 13.6 - 0.042 * w * w + rr.uniform(-0.3, 0.4)
            m = max(2, int((zt - z0) / 7.5))
            for k in range(m):
                a, b_ = z0 + (zt - z0) * k / m, z0 + (zt - z0) * (k + 1) / m
                fr = -2.6 - 1.7 * (1 - (w / R0) ** 2) + rr.uniform(-0.8, 0.8)
                hull(('ziemia', 'ziemia2', 'ziemia')[rr.randrange(3)], [(rr.uniform(0.2, 1.6), w + sy * W * rr.uniform(0.5, 0.8), zz + rr.uniform(-0.9, 0.9)) for sy in (-1, 1) for zz in (a - 0.6, b_ + 0.4)] +
                     [(fr + rr.uniform(-0.5, 0.5), w + sy * W * 0.47, zz) for sy in (-1, 1) for zz in (a + 0.3, b_ - 0.3)] +
                     [(2.6, w * 0.9, (a + b_) / 2)])
        for k in range(16):       # stones held in the roots
            a, q = rr.uniform(0.15, math.pi * 0.98), rr.uniform(10, 20)
            rock(('skala', 'skala2', 'skala3')[k % 3], (-3.6, q * math.cos(a), 22 + q * math.sin(a) * 0.95), (1.3, rr.uniform(1.2, 2.4), rr.uniform(1.0, 1.9)), 700 + k, 9)
        # moss and grass still growing on the plate's top edge
        for k in range(9):
            a = math.pi * (0.1 + 0.1 * k)
            rock('mech2' if k % 2 else 'mech', (0.2, 22.3 * math.cos(a), 22 + 22.0 * math.sin(a)), (3.6, 4.0, 2.1), 740 + k, 10)
        G = 'korzenie'
        nr = 30
        for k in range(nr):
            a = math.tau * k / nr + rr.uniform(-0.07, 0.07)
            ca, sa = math.cos(a), math.sin(a)
            if sa < -0.55 and abs(ca) < 0.72:
                continue                                 # the hollow stays open
            big = k % 3 == 0
            L = rr.uniform(27.5, 32.0) if big else rr.uniform(23.5, 27.0)
            r = rr.uniform(1.3, 1.75) if big else rr.uniform(0.7, 1.05)
            if sa < -0.1:
                L = min(L, 21.0 / -sa)                   # down to the ground, no further
            q0 = rr.uniform(3.5, 6.0) if big else rr.uniform(6.0, 13.0)
            bend = rr.uniform(-0.3, 0.3) * (0.35 if sa < 0.15 else 1.0)

            def pt(q, aa, x):
                return (x, q * math.cos(aa), max(0.2, 22 + q * math.sin(aa)))
            P = [pt(q0, a - bend * 0.6, -3.2), pt(max(12, q0 + 3), a + bend * 0.8, -5.3), pt(20, a + bend * 0.3, -4.4 - rr.uniform(0, 1.2)), pt(L * 0.9, a + bend * 1.5, -3.4 - rr.uniform(0, 2.5)), pt(L, a + bend * 2.4, -5.4 - rr.uniform(0, 3.0))]
            root(P, r, r * 0.2, ('korzen', 'korzen2', 'kora')[k % 3], 6 if big else 5)
            if big:
                b0 = Vector(P[2])
                root([b0, pt(25, a + bend + 0.17, -6.8), pt(28.5, a + bend + 0.26, -6.2)], r * 0.5, r * 0.12, 'korzen2', 4)
        # the knot in the middle, arches of root over the den's mouth
        for k in range(5):       # a burl of twisted wood, no single hub
            a = 1.3 * k + 0.4
            rock(('korzen2', 'kora', 'korzen')[k % 3], (-3.6, 3.4 * math.cos(a), 22 + 3.4 * math.sin(a)), (2.0, 3.4, 3.0), 760 + k, 11)
        root([(-4.4, -3, 19), (-6.0, -8.4, 15.6), (-6.4, -11.8, 8.4), (-7.6, -13.4, -0.5)], 1.5, 0.8, 'korzen', 6)
        root([(-4.4, 3, 19), (-6.2, 8.8, 15.4), (-6.2, 11.9, 8.0), (-8.0, 13.6, -0.5)], 1.55, 0.85, 'korzen2', 6)
        for w, L in ((-5.2, 3.6), (-2.4, 2.3), (0.8, 3.0), (3.6, 2.1), (5.6, 3.4)):   # rootlets fringe the arch
            limb('kora_z', (-3.6, w * 1.2, 13.6), (-3.9, w * 1.15, 13.0 - L), 0.32, 0.07, 4)
        # ---- the den: earth walls under the trunk, dark inside
        G = 'gawra'
        for sd in (-1, 1):
            for k in range(4):
                xx = 1.6 + k * 4.2
                hull(('ziemia', 'ziemia2')[k % 2], [(xx + dx, sd * (w0 + rr.uniform(-0.2, 0.3)), z) for dx in (-2.7, 2.7) for w0, z in ((9.4 - 0.7 * k, -0.6), (8.4 - 0.6 * k, 9), (6.0 - 0.4 * k, 13.6), (14.0 - 0.9 * k, -0.6), (10.4 - 0.6 * k, 12.4))])
        hull('ciemny', [(17.5, w, z) for w in (-7, 7) for z in (-0.6, 13.6)] + [(20.5, w, z) for w in (-8, 8) for z in (-0.6, 12.5)])
        hull('ciemny', [(xx, w, 13.6) for xx in (2, 19) for w in (-6.5, 6.5)] + [(xx, w, 12.4) for xx in (2.6, 18.5) for w in (-4.0, 4.0)])
        hull('mech3', [(xx, w, z) for xx in (18, 23) for w, z in ((-9, -0.5), (9, -0.5), (-5, 10), (5, 10))] + [(26, -5, -0.5), (26, 5, -0.5)])
        for sd in (-1, 1):    # mossy earth heaped against the trunk's foot
            for k in range(3):
                rock(('mech', 'mech3', 'mech2')[k], (6 + k * 5.5, sd * (12.2 - k), 1.5), (4.4, 3.2, 6.8 - 1.2 * k), 790 + k + 5 * sd, 12)
        bed_heap((7.0, 0, 0), 5.4, 801)
        LIGHTS.append((tuple(XF @ Vector((3.0, 0.0, 9.0))), 1300, (1.0, 0.80, 0.58)))


def bed_heap(c, r, seed, cones=0):
    """A bear's bed: a low ring heap of leaves with branches laid round."""
    rr = random.Random(seed)
    x, y, z = c
    hull('liscie2', [(x + r * k * math.cos(a), y + r * k * math.sin(a), z + h) for a in [i * math.tau / 10 for i in range(10)] for k, h in ((1.0, -0.2), (0.82, 0.75))])
    hull('liscie', [(x + r * k * math.cos(a), y + r * k * math.sin(a), z + h) for a in [i * math.tau / 9 + 0.2 for i in range(9)] for k, h in ((0.8, 0.6), (0.55, 0.95))])
    for k in range(13):
        a = math.tau * k / 13 + rr.uniform(-0.2, 0.2)
        q = r * rr.uniform(0.82, 1.02)
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z + rr.uniform(0.5, 1.1)))
        t = Vector((-math.sin(a), math.cos(a), rr.uniform(-0.12, 0.12))) * rr.uniform(1.2, 2.2) * r / 4.5
        limb(('kora_s', 'kora', 'kora2')[k % 3], p - t, p + t, 0.2, 0.09, 4)
    for k in range(12):
        a, q = rr.uniform(0, math.tau), r * rr.uniform(0.1, 0.95)
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z + 0.95))
        s = rr.uniform(0.35, 0.6)
        b_ = a * 3
        face(('liscie3', 'liscie', 'liscie2')[k % 3], [p + Vector((s * math.cos(b_), s * math.sin(b_), 0.05)), p + Vector((-s * 0.5 * math.sin(b_), s * 0.5 * math.cos(b_), 0.15)), p - Vector((s * math.cos(b_), s * math.sin(b_), -0.05)), p + Vector((s * 0.5 * math.sin(b_), -s * 0.5 * math.cos(b_), 0.15))], (0, 0, 1))


def trees():
    global G
    G = 'olbrzym_l'
    giant(DEN_A, 13.5, 76, 5.2, -0.15, 21, lean=(-7, 3))
    G = 'olbrzym_p'
    giant(DEN_B, 20.5, 64, 4.7, math.radians(200), 34, lean=(7, -3))
    G = 'olbrzym_t'
    giant(DEN_C, 16.5, 78, 5.0, math.radians(-62), 47, rd=7.6, lean=(-3, 2))
    G = 'swierki'
    for i, (x, y, h) in enumerate(((-54, -38, 25), (-62, -15, 34), (-61, 4, 27), (-43, 52, 36), (-52, 50, 29), (-30, 58, 32), (27, 62, 30),
                                   (50, 60, 26), (61, 6, 30), (60, -8, 36), (56, -32, 29), (54, -45, 20), (-46, -55, 19), (39, -57, 17), (-57, -49, 21),
                                   (-41, 34, 24), (57, -54, 18), (-2, 63, 24), (58, 46, 20))):
        spruce(x, y, ground_z(x, y), h, 900 + i)
    # saplings growing on the fallen trunk
    for i, (s, w, h) in enumerate(((22, 4.6, 9), (43, -4.4, 7), (57, 4.2, 8))):
        x, y = FT[0] + s * UX - w * UY, FT[1] + s * UY + w * UX
        spruce(x, y, 28.2, h, 930 + i)


# ---------------------------------------------------------------- the hunting ground's traces
def clawed(x, y, h, r, a0, seed, post=False):
    """A clawed dead trunk (post: a rubbed scratching post, the bark gone)."""
    rr = random.Random(seed)
    with place((x, y, ground_z(x, y))):
        limb('kora_s' if post else 'kora', (0, 0, -0.8), (0, 0, h * 0.62), r * 1.08, r * 0.94, 8)
        for k in range(6):
            a = k * math.tau / 6 + 0.2
            hull('drewno_j' if k % 3 == 0 else ('kora_s' if post else 'kora'), [(q * r * math.cos(a + da), q * r * math.sin(a + da), h * 0.60) for q in (0.25, 0.93) for da in (-0.62, 0.62)] +
                 [(0.72 * r * math.cos(a), 0.72 * r * math.sin(a), h * rr.uniform(0.70, 1.0))])
        for k in range(5):
            a = k * math.tau / 5 + 0.4
            limb('kora2', (0.5 * r * math.cos(a), 0.5 * r * math.sin(a), 1.3), (2.2 * r * math.cos(a), 2.2 * r * math.sin(a), -0.5), r * 0.45, r * 0.16, 5)
        gouges(0, 0, r, h * 0.57, a0, seed, 4, h * 0.2)
        gouges(0, 0, r * 1.03, h * 0.32, a0 + 0.5, seed + 1, 4, h * 0.17)
        for k in range(3):
            a = a0 + rr.uniform(-0.9, 0.9)
            d = r + rr.uniform(1.2, 2.4)
            box('kora_s', (d * math.cos(a), d * math.sin(a), 0.15), (1.3, 0.4, 0.15), (0.1, 0.1, rr.uniform(0, 3)))


def shroom(x, y, z, s, seed, n=4, light=0):
    rr = random.Random(seed)
    for k in range(n):
        a, q = rr.uniform(0, math.tau), (0 if k == 0 else s * rr.uniform(0.7, 1.3))
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        ss = s * (1.0 if k == 0 else rr.uniform(0.45, 0.75))
        lx, ly = rr.uniform(-0.2, 0.2) * ss, rr.uniform(-0.2, 0.2) * ss
        limb('trzon', (px, py, z - 0.3), (px + lx, py + ly, z + 1.15 * ss), 0.2 * ss, 0.14 * ss, 4)
        pts = [(px + lx + 0.85 * ss * math.cos(t), py + ly + 0.85 * ss * math.sin(t), z + 1.0 * ss) for t in [i * math.tau / 5 for i in range(5)]]
        hull('grzyb' if k % 2 == 0 else 'grzyb2', pts + [(px + lx + 0.5 * ss * math.cos(t), py + ly + 0.5 * ss * math.sin(t), z + 1.5 * ss) for t in [i * math.tau / 3 + 0.3 for i in range(3)]])
    if light:
        LIGHTS.append((tuple(XF @ Vector((x, y, z + 2.6 * s))), light, (0.25, 1.0, 0.86)))


def fern(x, y, s, seed, z=None):
    rr = random.Random(seed)
    z = ground_z(x, y) if z is None else z
    for k in range(7):
        a = k * math.tau / 7 + rr.uniform(-0.3, 0.3)
        c, sn = math.cos(a), math.sin(a)
        L = s * rr.uniform(0.85, 1.2)
        w = 0.25 * s
        p1 = (x + c * L * 0.5, y + sn * L * 0.5, z + 0.75 * s)
        p2 = (x + c * L, y + sn * L, z + 0.42 * s)
        m = 'paproc' if k % 2 else 'paproc2'
        face(m, [(x, y, z), (p1[0] - sn * w, p1[1] + c * w, p1[2]), (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))
        face(m, [(p1[0] - sn * w, p1[1] + c * w, p1[2]), p2, (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))


def cone(x, y, z, a, s=0.42):
    with place((x, y, z + s * 0.6), rz=a, ry=1.45):
        hull('szyszka', [(s * math.cos(t), s * math.sin(t), 0) for t in [i * math.tau / 5 for i in range(5)]] + [(0.5 * s * math.cos(t), 0.5 * s * math.sin(t), 1.5 * s) for t in [i * math.tau / 4 for i in range(4)]] + [(0, 0, -0.5 * s)])


def bone(x, y, a, s, seed, z=None):
    z = ground_z(x, y) if z is None else z
    with place((x, y, z + 0.2 * s), rz=a):
        limb('kosc', (-1.4 * s, 0, 0), (1.4 * s, 0, 0), 0.17 * s, 0.15 * s, 5)
        for sx in (-1, 1):
            for sy in (-1, 1):
                blob('kosc2', (sx * 1.45 * s, sy * 0.17 * s, 0.02), (0.26 * s, 0.22 * s, 0.22 * s), seed, 6)


def deer_skull(x, y, z, rz, s=1.0):
    with place((x, y, z), rz=rz):
        hull('kosc', [(px * s, py * s, pz * s) for px, py, pz in ((-0.55, 0.5, 0), (0.55, 0.5, 0), (-0.5, 0.4, 0.95), (0.5, 0.4, 0.95), (-0.55, -0.4, 0.8), (0.55, -0.4, 0.8), (-0.24, -2.0, 0.05), (0.24, -2.0, 0.05), (0, -1.9, 0.4))])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.45 * s, -0.35 * s, 0.6 * s), (0.24 * s, 0.3 * s, 0.26 * s))
            root([(sx * 0.4 * s, 0.4 * s, 0.85 * s), (sx * 1.2 * s, 0.9 * s, 1.8 * s), (sx * 1.6 * s, 0.6 * s, 3.0 * s)], 0.14 * s, 0.05 * s, 'kosc2', 4)
            limb('kosc2', (sx * 1.2 * s, 0.9 * s, 1.8 * s), (sx * 2.1 * s, 1.4 * s, 2.3 * s), 0.09 * s, 0.03, 4)


def ribs(x, y, rz, s):
    """An old clean ribcage half sunk in the needles."""
    with place((x, y, ground_z(x, y)), rz=rz):
        limb('kosc2', (-3.2 * s, 0, 0.3), (3.4 * s, 0, 0.3), 0.3 * s, 0.2 * s, 5)
        for i in range(5):
            xx, q = (-2.2 + i * 1.15) * s, s * (1.0, 1.15, 1.1, 0.95, 0.7)[i]
            for sd in (-1, 1):
                if i == 3 and sd == 1:
                    continue                             # one rib lost
                root([(xx, 0, 0.3), (xx + 0.1, sd * 1.35 * q, 0.75 * q), (xx + 0.25 * s, sd * 1.5 * q, 1.9 * q), (xx + 0.5 * s, sd * 0.85 * q, 2.8 * q)], 0.17 * s, 0.07 * s, 'kosc', 4)


def seat():
    """The hunter's abandoned high seat: a square platform with a low rail round a broken-topped pine, a leaning ladder."""
    global G
    G = 'ambona'
    x, y = 41.0, -43.0
    z = ground_z(x, y)
    H = 12.5
    with place((x, y, z), rz=0.35):
        tube([(0, 0, -1), (0, 0, 8), (0.2, 0, 16), (0.6, 0.2, 24)], [1.9, 1.55, 1.3, 0.8], 5, 610)
        limb('kora_s', (0.6, 0.2, 23.6), (0.9, 0.2, 27.5), 0.75, 0.0, 5)
        for a, zz in ((2.4, 19), (4.3, 21.5)):
            limb('kora_s', (0.3, 0, zz), (0.3 + 4 * math.cos(a), 4 * math.sin(a), zz + 1.5), 0.4, 0.1, 4)
        for i in range(7):
            if i == 5:
                continue
            box('deska' if i % 2 else 'deska2', (-3.9 + i * 1.3, 0, H), (1.16, 8.8 - 0.5 * (i % 3), 0.35), (0, 0.02 * (i - 3), 0))
        for sy in (-1, 1):
            box('kora2', (0, sy * 2.3, H - 0.45), (9.0, 0.6, 0.55))
        for sx in (-1, 1):
            for sy in (-1, 1):
                limb('kora2', (sx * 0.9, sy * 0.9, H - 5.5), (sx * 3.7, sy * 2.3, H - 0.6), 0.32, 0.28, 5)
                box('deska2', (sx * 4.2, sy * 4.0, H + 1.2), (0.42, 0.42, 2.4))
        box('deska', (0, 4.2, H + 2.2), (8.8, 0.25, 0.4))
        box('deska', (4.3, 0, H + 2.2), (0.25, 8.4, 0.4))
        box('deska', (-4.3, 0.6, H + 1.9), (0.25, 7.2, 0.4), (0.09, 0, 0))
        # the ladder on the open front side
        for sx in (-1, 1):
            beam('deska2', (sx * 1.15 - 1.6, -8.2, -0.4), (sx * 1.0 - 1.6, -4.3, H + 1.6), 0.36, 0.42)
        for i in range(8):
            if i == 5:
                continue
            t = (i + 0.9) / 8.9
            box('deska', (-1.6, -8.2 + 3.5 * t, -0.4 + (H + 0.8) * t), (2.5, 0.35, 0.28), (0, 0.06 if i == 3 else 0, 0))
        blob('skora', (2.6, 2.4, H + 0.7), (1.0, 0.8, 0.75), 612, 10)            # a forgotten satchel
        box('skora', (2.6, 1.55, H + 0.75), (1.3, 0.15, 0.6))
    # the dropped lantern by the way in, still glowing
    G = 'latarnia'
    lx, ly = 14.0, -40.0
    with place((lx, ly, 0.62), rz=0.7, rx=1.30):
        s = 1.15
        cyl('metal', (0, 0, 0.62 * s), 0.62 * s, 0.5 * s, 6, 0.14 * s)
        cyl('ogien', (0, 0, -0.5 * s), 0.42 * s, 1.1 * s, 6)
        cyl('metal', (0, 0, -0.72 * s), 0.6 * s, 0.24 * s, 6)
        for k in range(3):
            a = k * math.tau / 3
            box('metal', (0.5 * s * math.cos(a), 0.5 * s * math.sin(a), 0.05), (0.1, 0.1, 1.2 * s))
        root([(0.42 * s, 0, 1.0 * s), (0.3 * s, 0, 1.6 * s), (-0.3 * s, 0, 1.6 * s), (-0.42 * s, 0, 1.0 * s)], 0.06, 0.06, 'metal', 4)
    LIGHTS.append(((lx, ly - 0.3, 2.0), 1000, (1.0, 0.62, 0.30)))


def small():
    global G
    G = 'pnie'
    clawed(-14.5, -51.0, 17, 1.6, -0.6, 111)
    clawed(16.0, -53.5, 14, 1.4, -2.4, 112)
    clawed(20.0, -7.0, 13, 1.3, -2.7, 113, post=True)
    clawed(-23.0, -24.0, 11, 1.2, 0.2, 114, post=True)
    clawed(18.0, 1.5, 9, 1.1, -2.2, 115, post=True)
    clawed(37.5, 5.0, 12, 1.3, -2.6, 116)
    # logs on the floor
    for (a, b_, r0, r1) in (((21, -30, 1.1), (15.5, -13.5, 0.9), 1.3, 1.0), ((-23.5, 12, 1.0), (-19.5, 25, 0.9), 1.2, 0.9)):
        limb('kora', a, b_, r0, r1, 8)
        d = (Vector(b_) - Vector(a)).normalized()
        limb('drewno_j', Vector(b_) - d * 0.05, Vector(b_) + d * 0.1, r1 * 0.85, r1 * 0.8, 8)
        limb('drewno_j', Vector(a) + d * 0.05, Vector(a) - d * 0.1, r0 * 0.85, r0 * 0.8, 8)
        for t in (0.3, 0.68):
            c = Vector(a) + (Vector(b_) - Vector(a)) * t + Vector((0, 0, r0 * 0.8))
            rock('mech2', c, (1.3, 1.6, 0.5), int(t * 100) + 3, 9)
    G = 'legowiska'
    bed_heap((DEN_A[0] + 0.5, DEN_A[1], 0), 4.2, 811)
    bed_heap((DEN_B[0] - 0.2, DEN_B[1], 8.0), 4.0, 812)
    bed_heap((DEN_C[0], DEN_C[1], 4.0), 3.6, 813)
    bed_heap((18.5, 21.0, ground_z(18.5, 21) - 0.1), 3.8, 814)
    G = 'grzyby'
    for i, (x, y, s, L) in enumerate(((-26.0, 3.5, 1.7, 130), (-25.5, -17.5, 1.4, 90), (-20.5, 18.5, 1.8, 130), (3.5, 6.0, 1.5, 110), (29.5, -12.5, 1.4, 90), (21.5, 31.0, 2.1, 150), (-7.5, 40.5, 1.9, 130),
                                      (24.0, -21.5, 1.5, 100), (-17.5, -48.0, 1.3, 70), (-13.5, 47.5, 1.5, 0), (38.0, 14.0, 1.5, 70), (-45.0, -13.5, 1.5, 80), (12.0, 17.0, 1.3, 60), (35.5, -35.5, 1.2, 60), (-44, 14.5, 1.4, 60), (26.5, 3.5, 1.3, 0))):
        shroom(x, y, ground_z(x, y), s, 1200 + i, 4, L)
    for i, (s, w) in enumerate(((16, -3.8), (30, 4.4), (49, -3.6), (61, 3.4))):    # on the trunk's top
        shroom(FT[0] + s * UX - w * UY, FT[1] + s * UY + w * UX, 28.6 - s * 0.02, 1.1, 1230 + i, 4, 50 if i % 2 == 0 else 0)
    with place((FT[0], FT[1], 0), rz=PHI):       # by the den's mouth
        for i, (xx, w, s) in enumerate(((-6.0, -16.0, 1.6), (-5.0, 16.4, 1.7), (3.0, 7.4, 1.2), (5.5, -6.9, 1.1))):
            shroom(xx, w, 0.1, s, 1240 + i, 5, (120, 120, 90, 90)[i])
    G = 'kosci'
    ribs(-21.5, -14.0, 0.9, 1.1)
    for i, (x, y, a, s) in enumerate(((-17.5, -8.0, 0.4, 1.2), (-21.0, -4.5, 1.5, 1.0), (6.0, -4.5, 2.3, 1.1), (-25.0, -9.5, 0.2, 1.0), (34.0, -23.5, 1.0, 1.0), (13.5, 24.5, 0.7, 1.1), (-15.5, 36.0, 2.0, 0.9))):
        bone(x, y, a, s, 1300 + i)
    deer_skull(8.5, -2.0, 0.1, 0.5, 1.15)
    deer_skull(35.0, -26.5, 8.0, -1.2, 0.9)
    G = 'jagody'
    for i, (x, y, s) in enumerate(((-28.0, -26.5, 1.8), (23.5, -12.0, 1.9), (-25, 25.5, 2.0), (9.5, 45, 1.9), (-38, -19.5, 1.8), (40, 24.5, 1.9), (-46, 27, 1.7), (22.5, -48.5, 1.7))):
        berry_bush(x, y, s, 1500 + i)
    rr = random.Random(141)
    for i in range(36):       # fallen cones and berries
        if i < 12:
            x, y = 16 + rr.uniform(-6, 6), 21 + rr.uniform(-6, 6)
        else:
            x, y = rr.uniform(-26, 27), rr.uniform(-46, 40)
        if math.hypot(x - PLAZA[0], y - PLAZA[1]) < 12.5 or bank_d(x, y) > -1 or abs(x) < 6 and y < -30:
            continue
        z = ground_z(x, y)
        if i % 4 == 3:
            for q in range(3):
                p = Vector((x + rr.uniform(-0.6, 0.6), y + rr.uniform(-0.6, 0.6), z + 0.2))
                hull('jagoda' if q else 'jagoda2', [p + Vector(v) * 0.24 for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
        else:
            cone(x, y, z, rr.uniform(0, 6.28), rr.uniform(0.36, 0.52))
    G = 'runo'
    n = k = 0
    while n < 80 and k < 6000:
        k += 1
        x, y = rr.uniform(-60, 60), rr.uniform(-60, 58)
        d = bank_d(x, y)
        s, w = trunk_local(x, y)
        if way_free(x, y, 3.2) or ramp_d(x, y) < 0.8 or edge_k(x, y) > 0.94 or (abs(w) < 11 and s > -9) or (d < 0 and d < -9 and n % 4):
            continue
        if any(math.hypot(x - q[0], y - q[1]) < 9.5 for q in (DEN_A, DEN_B, DEN_C)):
            continue
        sl = max(abs(ground_z(x + 1, y) - ground_z(x - 1, y)), abs(ground_z(x, y + 1) - ground_z(x, y - 1)))
        if sl > 2.2:
            continue
        fern(x, y, rr.uniform(1.8, 3.0), 1600 + n)
        n += 1
    for i, (s, w) in enumerate(((12, 4.2), (25, -4.2), (33, -4.5), (38, 4.3), (52, 4.0))):
        fern(FT[0] + s * UX - w * UY, FT[1] + s * UY + w * UX, 1.7, 1800 + i, z=28.6 - s * 0.02)


# ---------------------------------------------------------------- render-only context
# the game's terrain round the suggested placement, studs over the gully's floor: rows y -300..300, columns x -300..300, step 12
TERRAIN = """
45 38 25 24 22 20 19 19 18 17 16 15 15 14 14 15 16 17 16 16 16 16 15 15 16 16 6 2 3 3 3 16 16 17 17 17 17 17 11 13 17 17 17 17 17 18 19 19 19 16 16
45 40 25 24 22 19 18 19 19 18 17 16 15 14 14 15 16 17 16 16 17 17 16 15 16 16 6 2 2 2 3 16 17 17 17 9 7 8 11 18 17 17 16 16 17 17 16 17 17 17 16
45 41 26 25 22 20 19 20 20 19 17 16 16 16 15 15 15 15 15 16 17 18 16 16 16 15 3 2 2 2 2 3 3 4 5 7 15 16 17 17 17 17 16 16 16 15 15 16 17 16 16
44 43 28 24 24 22 20 20 19 19 19 18 17 16 15 15 15 15 14 15 16 16 15 14 15 15 2 2 2 2 5 16 17 18 18 19 18 17 18 18 17 18 17 16 15 14 15 16 16 16 16
47 45 31 25 25 24 22 21 20 19 20 18 17 16 16 16 16 15 15 15 16 15 15 14 14 12 2 2 2 2 7 16 17 18 19 19 18 18 18 17 17 17 17 16 15 15 15 15 16 17 16
50 48 38 28 27 26 24 23 22 20 19 18 17 15 15 16 16 15 16 15 16 15 14 14 14 9 2 2 2 2 11 16 18 18 19 19 19 18 18 17 16 16 16 15 14 14 14 15 16 16 15
53 50 47 38 29 26 26 25 23 22 19 17 16 16 16 16 16 15 16 17 17 15 13 14 14 2 2 2 2 2 16 18 18 18 18 19 18 18 17 16 16 14 14 14 14 15 14 15 16 19 21
56 52 49 48 42 33 28 26 24 22 20 18 17 17 16 16 17 17 16 17 16 15 14 14 14 2 2 2 2 2 17 18 18 18 18 18 17 17 17 16 14 13 14 14 14 15 15 15 18 24 27
60 55 52 50 49 44 36 28 24 24 21 20 19 18 17 16 17 17 18 18 16 15 15 14 13 2 2 2 2 2 17 17 18 18 18 17 17 17 17 16 14 14 14 14 14 14 16 16 20 27 28
63 58 55 53 51 47 45 38 27 24 23 22 21 19 18 18 18 18 19 19 18 17 16 16 5 1 1 2 2 10 16 16 17 18 17 18 18 18 19 17 16 15 15 15 15 16 16 17 20 26 27
65 60 59 57 56 52 49 46 37 25 23 22 22 19 19 18 19 19 19 18 17 17 17 16 1 0 0 1 2 15 17 18 17 17 17 18 19 19 19 18 17 16 16 15 16 17 17 18 18 24 26
66 63 61 61 60 56 53 50 45 33 24 22 22 21 19 19 18 19 19 18 17 17 17 16 0 -1 -1 0 0 16 18 17 17 17 17 17 18 18 18 18 18 16 17 16 17 18 18 18 17 19 22
67 64 62 62 61 60 56 53 46 43 31 23 23 22 20 19 19 19 18 18 17 17 17 16 0 0 0 0 0 15 18 16 16 17 17 17 17 17 18 17 17 16 16 16 17 18 18 18 17 17 17
68 68 66 64 62 61 59 54 51 47 40 27 23 22 22 20 18 18 18 18 17 16 17 15 1 1 1 1 0 18 17 16 16 17 17 17 16 16 17 18 18 17 16 16 17 18 18 18 17 17 18
68 68 67 66 64 63 62 58 54 51 45 33 24 23 21 20 18 17 17 18 17 16 16 12 1 1 1 1 1 18 17 17 16 17 16 16 17 17 17 17 17 17 16 16 17 18 18 18 18 18 18
68 67 67 66 65 64 63 60 56 53 47 36 24 22 21 19 18 16 16 17 17 18 16 13 1 1 1 1 2 18 18 17 16 15 16 16 17 17 18 18 17 18 17 17 18 18 18 18 18 19 19
68 68 68 67 66 65 63 61 58 55 48 40 26 22 21 20 18 17 16 17 17 17 16 9 1 1 1 1 3 4 6 10 14 17 17 17 18 18 18 18 17 16 16 16 16 17 17 17 18 18 19
69 69 68 68 68 66 64 62 60 55 47 42 30 22 22 21 19 17 16 17 16 16 17 6 1 1 1 1 10 18 18 17 16 17 17 18 19 18 18 18 18 17 16 15 15 16 16 17 18 18 19
71 70 71 70 69 69 67 65 59 53 50 46 33 22 21 21 20 18 16 16 16 16 16 1 0 1 1 1 15 18 18 18 19 18 18 17 18 17 17 17 17 16 15 15 14 14 16 18 19 20 21
73 73 73 72 72 72 69 65 59 54 51 46 38 24 21 21 20 18 16 16 16 15 15 0 0 1 0 0 17 18 18 18 19 19 18 18 17 16 16 16 16 16 15 14 14 16 18 20 21 22 23
74 74 74 74 74 74 72 67 60 56 53 49 44 29 22 21 21 19 17 16 16 16 16 0 0 1 0 0 17 18 18 19 19 19 18 17 16 15 15 15 16 16 16 16 16 19 21 22 22 24 24
74 73 74 74 76 77 73 67 61 57 54 52 47 36 25 22 22 20 17 16 15 16 17 0 0 1 1 0 16 17 18 19 18 18 18 18 17 16 16 15 16 16 17 18 20 22 23 25 28 30 33
74 74 75 76 78 77 71 65 61 59 57 55 48 42 28 24 23 20 17 16 16 16 16 0 0 0 0 1 16 17 18 18 18 18 18 18 18 16 16 15 15 17 18 20 22 23 26 36 44 46 49
77 77 76 79 78 74 70 65 63 62 59 57 53 47 37 26 24 21 19 16 16 16 17 0 0 0 0 0 15 16 17 17 18 18 19 19 18 17 16 16 16 18 20 23 24 25 38 48 50 53 54
79 80 81 79 76 72 70 68 67 65 62 58 55 48 42 28 24 22 20 18 16 17 16 1 0 0 0 0 16 16 16 17 18 19 20 19 18 17 16 16 18 20 22 23 24 36 50 54 56 56 57
79 77 77 75 73 70 70 70 69 67 63 60 56 52 45 29 24 23 20 18 16 17 16 1 0 0 0 0 15 15 15 17 17 18 19 19 18 18 18 19 20 22 22 23 32 49 56 58 59 59 60
76 73 72 70 68 68 70 72 70 68 64 60 55 52 46 29 23 22 21 18 17 16 16 1 0 0 0 2 16 16 15 17 17 18 18 18 19 21 21 21 22 22 23 32 44 55 59 61 62 62 64
72 69 68 66 66 68 70 70 68 67 65 60 56 51 47 32 23 22 21 19 17 16 16 1 0 0 0 2 15 14 14 15 16 17 18 18 20 21 22 22 22 23 33 44 51 59 63 64 64 66 68
67 66 66 68 68 68 70 70 70 68 67 63 58 52 48 38 25 22 21 20 18 16 17 10 0 0 0 8 15 14 14 14 15 18 19 21 22 23 23 22 25 38 47 51 58 63 67 68 67 68 71
63 63 66 70 70 70 73 75 76 74 71 67 60 53 50 46 33 22 21 19 18 16 16 16 4 0 4 16 16 15 15 16 17 20 21 22 23 23 23 27 39 51 53 57 61 67 71 71 71 71 74
62 64 68 73 75 75 77 80 84 81 75 68 62 55 52 49 43 27 21 20 18 17 15 17 18 18 18 16 16 16 16 17 18 21 22 23 22 24 30 41 50 55 58 61 65 72 75 75 75 75 78
64 67 72 76 79 80 83 86 88 85 78 69 64 58 55 50 47 33 21 20 18 16 16 16 17 17 17 16 16 18 18 20 20 21 22 23 28 34 42 50 53 58 62 66 71 77 78 78 78 78 81
67 70 74 78 79 82 86 89 87 85 80 74 66 61 57 52 48 40 23 20 18 16 15 15 16 16 16 16 18 20 21 21 21 22 23 28 38 44 47 53 56 61 66 70 76 79 80 79 78 79 81
69 72 76 79 81 84 88 86 85 83 78 70 64 63 60 56 50 45 30 21 19 16 15 16 16 16 17 18 19 21 22 22 22 23 28 36 41 49 54 57 60 65 69 75 80 79 80 79 78 80 82
70 73 77 80 83 86 85 82 81 81 76 68 63 63 63 60 54 48 36 22 19 18 16 16 15 17 18 19 20 22 22 22 23 29 35 38 44 50 56 60 64 68 72 77 77 76 77 78 78 79 82
70 74 78 80 84 85 82 79 79 78 76 70 66 65 64 63 59 53 42 27 20 19 19 17 16 17 18 20 21 22 21 24 31 36 38 42 46 52 58 61 63 68 71 74 74 74 75 76 77 79 82
72 75 79 80 83 86 81 77 76 76 75 72 68 67 66 64 61 56 48 33 21 20 19 17 17 18 19 20 21 21 24 34 39 39 42 47 52 57 61 62 64 67 71 71 71 73 74 74 76 79 81
74 77 80 82 83 85 82 79 77 75 73 71 69 68 66 63 59 57 49 40 26 21 20 18 18 19 21 21 21 23 35 41 44 46 50 53 58 63 64 63 64 67 68 68 69 73 74 75 77 80 83
79 79 80 83 84 85 83 80 78 74 71 71 69 68 66 62 59 57 54 46 34 22 21 19 18 20 21 22 26 38 44 46 50 55 59 61 62 66 66 65 66 65 64 64 67 72 74 76 78 81 85
81 81 82 83 84 87 84 81 78 74 71 69 68 67 65 62 59 57 54 47 40 26 20 20 20 20 24 32 42 46 49 53 58 62 63 63 63 67 68 67 66 65 64 64 68 73 76 78 80 82 84
81 80 80 83 83 85 85 82 79 76 72 68 66 64 63 61 59 57 55 50 45 34 25 22 23 32 41 47 48 52 55 59 64 66 66 65 65 66 66 64 64 65 65 66 71 75 78 80 81 83 85
82 81 80 81 80 81 83 82 78 76 72 68 64 63 61 60 58 56 55 50 46 44 40 39 44 47 47 53 56 59 61 64 66 67 67 67 67 66 65 64 64 66 66 66 71 75 78 80 82 85 86
83 82 82 81 78 78 80 82 78 76 72 68 63 62 62 61 58 56 56 51 49 47 46 47 48 49 52 56 60 61 63 65 66 68 69 69 68 68 68 67 67 67 66 67 70 74 76 80 85 86 85
82 81 81 80 78 78 78 78 79 78 74 68 66 66 65 63 59 57 57 56 53 52 50 49 51 54 56 60 62 63 64 65 67 69 69 69 68 69 70 70 70 69 68 69 71 73 76 82 86 83 82
83 80 79 78 76 76 76 74 72 71 74 74 72 72 70 67 63 60 59 58 57 56 54 54 56 58 61 64 64 65 66 67 68 68 68 68 69 71 72 72 71 68 67 69 72 74 77 83 83 81 80
84 82 79 76 73 72 72 71 69 68 71 76 78 77 74 72 68 65 62 59 58 59 60 60 61 63 63 64 65 66 68 70 70 69 69 71 72 72 72 71 68 66 66 68 70 73 78 84 81 80 78
85 83 80 75 70 67 68 68 67 66 69 73 77 79 77 74 72 69 65 61 60 61 62 62 63 62 63 65 68 69 70 72 71 69 69 71 72 73 71 68 66 66 66 69 71 73 79 83 80 79 77
83 80 77 73 67 62 62 65 65 65 67 71 76 79 79 77 75 75 72 67 64 64 63 63 62 62 64 67 71 72 72 70 70 70 69 70 72 73 72 68 66 65 68 71 72 74 80 81 78 78 78
80 77 74 70 66 61 61 62 62 64 66 71 76 78 79 78 78 78 77 77 73 70 67 65 64 65 68 70 72 71 70 69 70 70 71 72 73 73 73 70 64 64 67 70 71 74 79 78 78 77 77
76 73 70 66 63 62 61 61 62 65 67 71 74 78 78 77 80 80 78 77 78 76 72 68 66 66 68 70 71 70 69 70 73 74 74 74 74 73 72 70 66 64 65 66 66 70 76 77 76 76 77
72 69 65 62 60 60 61 62 63 66 68 71 74 78 77 78 81 80 78 77 77 77 74 70 66 65 66 68 69 71 72 74 77 77 76 76 74 72 71 71 69 66 65 65 65 69 74 77 77 77 79
"""
TG = [[float(v) for v in row.split()] for row in TERRAIN.strip().split('\n')]


def ctx_z(x, y):
    i, j = max(0.0, min(49.999, (x + 300) / 12)), max(0.0, min(49.999, (y + 300) / 12))
    a, b_ = int(i), int(j)
    u, v = i - a, j - b_
    return ((TG[b_][a] * (1 - u) + TG[b_][a + 1] * u) * (1 - v) + (TG[b_ + 1][a] * (1 - u) + TG[b_ + 1][a + 1] * u) * v)


def bear(x, y, rz, s=1.0, m='c_bear'):
    with place((x, y, ground_z(x, y)), rz=rz):
        with scaled(s):
            hull(m, [(sx * 1.35, yy, z) for sx in (-1, 1) for yy, z in ((-2.2, 2.0), (2.3, 1.9), (-2.0, 4.2), (2.2, 3.9))] + [(0, -1.4, 5.1), (0, 1.8, 4.5), (0, 3.0, 3.0)])
            hull(m, [(sx * 0.85, yy, z) for sx in (-1, 1) for yy, z in ((-2.0, 2.9), (-3.7, 2.9), (-3.6, 4.5), (-2.0, 4.9))])
            hull('c_bear2', [(sx * 0.42, yy, z) for sx in (-1, 1) for yy, z in ((-3.5, 2.9), (-4.7, 2.9), (-4.6, 3.6), (-3.5, 3.9))])
            box('c_nos', (0, -4.72, 3.5), (0.45, 0.2, 0.3))
            for sx in (-1, 1):
                blob(m, (sx * 0.72, -2.8, 4.85), (0.34, 0.2, 0.36), 3, 7)
                for yy in (-1.5, 1.6):
                    limb(m, (sx * 0.95, yy, 2.6), (sx * 1.0, yy - 0.15, 0), 0.72, 0.55, 6)


def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    f = 6.0
    for i in range(-50, 50):
        for j in range(-50, 50):
            x, y = i * f, j * f
            c = [(x, y), (x + f, y), (x + f, y + f), (x, y + f)]
            if all(edge_k(px, py) < 0.985 for px, py in c):
                continue
            q = []
            for px, py in c:
                z = ctx_z(px, py)
                k = edge_k(px, py)
                if k < 1.25:                    # meets the model's edge
                    g = ground_z(px, py) if k < 1 else ground_z(px / k, 1 + (py - 1) / k)
                    z += (g - 0.25 - z) * (1 - smooth((k - 1.0) / 0.25))
                    if k < 0.985:
                        z -= 1.5
                q.append((px, py, z))
            steep = max(p[2] for p in q) - min(p[2] for p in q) > 6.5
            fl = max(p[2] for p in q) < 3
            road = fl and abs(x + f / 2) < 5 + 2 * math.sin(y * 0.05)
            face('c_cliff' if steep else ('c_road' if road else rr.choice(('c_g1', 'c_g2', 'c_g3') if fl else ('c_g1', 'c_g2'))), q, (0, 0, 1))
    k = 0
    while k < 230:
        a, d = rr.uniform(0, math.tau), rr.uniform(74, 290)
        x, y = math.cos(a) * d, math.sin(a) * d
        if edge_k(x, y) < 1.05 or (y < -40 and ctx_z(x, y) < 13) or (y < -66 and abs(x) < 95 and k % 5):
            k += 0 if rr.random() < 0.8 else 1
            continue
        z = ctx_z(x, y)
        h = rr.uniform(24, 42) * (0.7 if y < -60 and abs(x) < 90 else 1)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.3), 1.0, 0.7, 5)
        for q in range(3):
            cyl('c_pine' if (k + q) % 2 else 'c_pine2', (x, y, z + h * (0.18 + 0.25 * q)), h * (0.22 - 0.05 * q), h * 0.4, 6, 0.0, (0, 0, rr.uniform(0, 1)))
        k += 1
    for k in range(12):
        x = -1500 + k * 270 + rr.uniform(-60, 60)
        y = 1300 + rr.uniform(-150, 150)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(230, 320), rr.uniform(260, 400), 6, 0.0, (0, 0, k * 0.4))
    for (fx, fy, frz) in ((3.0, -47.0, 0.1),):
        with place((fx, fy, ground_z(fx, fy)), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
    bear(-3.0, -17.0, -0.5, 1.3)
    bear(12.0, -23.0, -0.9, 1.25)
    bear(33.5, -16.0, -1.0, 1.25)


HAZE = '#6F90A6'


def material(name, haze=False):
    m = bpy.data.materials.get(name)
    if m is None:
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


def add_mist():
    """Render only (after the export): haze by distance, thicker near the gully's bottom, in every material."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.node_tree.nodes.get('haze'):
            continue
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
        bs = N['Principled BSDF']
        cam, geo, sep = N.new('ShaderNodeCameraData'), N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeSeparateXYZ')
        L.new(geo.outputs['Position'], sep.inputs[0])

        def mth(op, a, b_=None):
            n = N.new('ShaderNodeMath')
            n.operation = op
            for i, v in enumerate((a, b_)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L.new(v, n.inputs[i])
            return n.outputs[0]
        low = mth('EXPONENT', mth('MULTIPLY', mth('MAXIMUM', sep.outputs['Z'], 0.0), -0.16))
        dens = mth('ADD', mth('MULTIPLY', low, 0.0036), 0.0010)
        fac = mth('MINIMUM', mth('SUBTRACT', 1.0, mth('EXPONENT', mth('MULTIPLY', mth('MULTIPLY', cam.outputs['View Distance'], dens), -1.0))), 0.86)
        em = N.new('ShaderNodeEmission')
        em.name = 'haze'
        em.inputs['Color'].default_value = (*lin(HAZE), 1)
        em.inputs['Strength'].default_value = 0.42
        lp = N.new('ShaderNodeLightPath')
        mix = N.new('ShaderNodeMixShader')
        L.new(mth('MULTIPLY', fac, lp.outputs['Is Camera Ray']), mix.inputs[0])
        L.new(bs.outputs[0], mix.inputs[1])
        L.new(em.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs['Surface'])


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
    stops = [(0.0, '#8E8A92'), (0.05, '#6E7A92'), (0.16, '#475876'), (0.4, '#283654'), (1.0, '#141C32')]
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
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '1.0'))
    setup_world()
    for name, e, col, rot in (('sun', 3.6, (1.0, 0.74, 0.52), (41, 0, 2)), ('fill', 1.5, (0.52, 0.70, 1.0), (50, 0, -58))):
        L = bpy.data.lights.new(name, 'SUN')
        L.energy, L.color, L.angle = e, col, 0.05
        o = bpy.data.objects.new(name, L)
        o.rotation_euler = Euler([math.radians(v) for v in rot], 'XYZ')
        sc.collection.objects.link(o)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = wgt, col, 0.8
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((46.0, -84.0, 78.0), (4.0, 14.0, 14.0), 24, 'PERSP'),      # (1) hero 3/4 from the front left
        ((6.0, -112.0, 46.0), (4.0, 14.0, 22.0), 26, 'PERSP'),      # (2) from the front right, the trunk across the gully
        ((-21.0, -21.5, 7.0), (-8.5, 11.0, 14.0), 16, 'PERSP'),       # (3) the plaza: the main den under the root plate
        ((1.5, -76.0, 5.6), (-1.0, 0.0, 17.0), 19, 'PERSP'),          # (4) player eye on the approach road
        ((0.0, 0.0, 300.0), (0.0, 0.0001, 0.0), 0, 'ORTHO'),          # (5) top-down check: --shots 5 --out <dir>, not committed
    ]
    if arg('--dbg'):     # scratch close-up: --dbg x,y,z,tx,ty,tz,lens several with ';' (<ver>_dbgN.png)
        v = [[float(c) for c in q.split(',')] for q in arg('--dbg').split(';')]
        shots = [(tuple(q[0:3]), tuple(q[3:6]), q[6], 'PERSP') for q in v]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 230.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        out = arg('--out', HERE)
        sc.render.filepath = os.path.join(out, '%s_%s.png' % (VER, 'dbg%d' % i if arg('--dbg') else i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    rocks()
    fallen()
    trees()
    seat()
    small()
    sc = bpy.context.scene
    model = bpy.data.collections.new('gawra_czarnych')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %2d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    # the plaza and the way in are flat and empty; the ramps and the trunk's top can be walked (nothing above them)
    dg = bpy.context.evaluated_depsgraph_get()

    def probe(name, pts, top, tol):
        bad = set()
        for x, y, z in pts:
            hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x, y, z + top)), Vector((0, 0, -1)))
            if not hit or abs(loc.z - z) > tol:
                bad.add((round(x), round(y), ob.name if ob else None, round(loc.z - z, 1)))
        print('OPEN', name, 'ok' if not bad else sorted(bad, key=str)[:14])
    probe('plaza', [(PLAZA[0] + r * math.cos(a), PLAZA[1] + r * math.sin(a), 0) for r in (0, 4, 8, 12, 14) for a in [i * math.tau / 24 for i in range(24)]], 9.5, 0.2)
    probe('way in', [(x + PLAZA[0] * (y + 48) / 22 if y > -48 else x, y, 0) for y in range(-64, -20, 2) for x in (-4, -2, 0, 2, 4)], 12, 0.2)
    for i, (hw, P) in enumerate(RAMPS):
        pts = []
        for a, b_ in zip(P, P[1:]):
            L = math.hypot(b_[0] - a[0], b_[1] - a[1])
            for t in [k / 8 for k in range(9)]:
                for o in (-2, 0, 2):
                    pts.append((a[0] + (b_[0] - a[0]) * t - (b_[1] - a[1]) / L * o, a[1] + (b_[1] - a[1]) * t + (b_[0] - a[0]) / L * o, a[2] + (b_[2] - a[2]) * t))
        probe('ramp %d' % i, pts, 7.5, 1.3)
    probe('trunk top', [(FT[0] + s * UX - w * UY, FT[1] + s * UY + w * UX, 29.1 - (s - 9) * 0.027) for s in range(8, 66, 2) for w in (-1.5, 0, 1.5)], 7.5, 1.2)
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(arg('--out', HERE), VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        add_mist()
        render_all()


main()
