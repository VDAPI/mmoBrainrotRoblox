"""Wilcze Legowisko v03 (swiat.wilcze-legowisko): the Wolves' Den on Wilcze Wzgorza (Szepczace Laki, lvl 4-8).

v02 (2026-12-26, after the critic's 83): the same plan (tor at +Y, three dens at its foot, the Howling Rock and its ramp,
the pool, the plaza, the gate of two stones), but a dark, higher, jagged tor; the middle den a great cave mouth under
broken brows with hanging rock teeth, the bone midden before it; the trodden earth painted into the ground's own mesh (no
plates over the grass, no rims), the runs sunk a little; the pack leader's lookout, a bare flat rock on a low rise in the
middle of the Elite's circle; spruces with raking claw marks for the round oaks; bones of true size, bleached clean.

v03 (2026-12-26, after the critic's 84): the fall lands in a basin of its own and runs over stones into the pool; the ramp has
one worn path painted into one mesh; the pack leader's rock stands raised at the edge of the Elite's circle, two steps up to
it, a clawed stone leaning over it and a great stag's skull behind; the Howling Rock is one tapering overhang growing out
of the crag; some fangs are snapped, split or lean further; every claw mark is another one and lies on its rock.

Units: 1 Blender unit = 1 stud (the placement enlarges it 1.5 times). Origin = the footprint's middle at terrain level. The
approach comes from -Y. Blender Z up, the GLB is Y up (game: x, z, -y). One object per element group (legowisko_<group>),
each with its own material slots, object origin = bottom centre; the 1-stud marker `world_wolf_den_01__ref` at the origin.

    /tmp/bpyenv/bin/python build_v03.py [--ver v03] [--out dir]

Pictures: tools/swiat/podglad_gracza.py (the way in, the plaza, the Elite's place, from above, in the game's scale).
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v03')
OUT = arg('--out', HERE)
REF = 'world_wolf_den_01'
PREFIX = 'legowisko_'

PAL = {
    # weathered grey rock in layers, dark undersides, the dens' dark
    'skala': '#5F6469', 'skala2': '#4A4E54', 'skala3': '#747A7D', 'skala_j': '#888D8D', 'skala_c': '#2F3237', 'mrok': '#0B0A0C',
    # bright grass, trodden and flattened grass, earth
    'trawa': '#668E46', 'trawa2': '#577D3D', 'trawa3': '#749A4C', 'mech': '#4B6B38', 'wygon': '#7F8C4C',
    'sloma': '#A08E56', 'sloma2': '#857748', 'ziemia': '#786448', 'ziemia2': '#67553D', 'wygon2': '#7C784A',
    # bark, scratched wood, foliage
    'kora': '#43352B', 'kora2': '#5E4B3A', 'drewno_j': '#C09A68', 'martwe': '#8A7D6C', 'igly': '#2C5236',
    'igly2': '#3A663C', 'lisc': '#4F7A3A', 'lisc2': '#5D8C3E', 'trzcina': '#7C8A48',
    'kwiat_z': '#EAC94A', 'kwiat_b': '#F2EFE6', 'kwiat_f': '#9A78C0', 'kwiat_n': '#6F8FD0',
    # bones, fur, water, eyes
    'kosc': '#E6DFCE', 'kosc2': '#CFC5AE', 'oczodol': '#2A2420', 'siersc': '#A9A8A6', 'siersc2': '#6F6E70',
    'woda': '#5E92AE', 'woda2': '#DCEFF6', 'woda3': '#8EC3DA', 'oko': '#FFC23A',
}
EMIT = {'oko': 5.0}
ROUGH = {'woda': 0.08, 'woda2': 0.3, 'woda3': 0.15}
METAL = {}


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


# ---------------------------------------------------------------- layout
RX, RY = 66.0, 62.0                      # the footprint's outline
PX, PY, PR = 0.0, -20.0, 17.0            # the pack's plaza: flat, trodden, empty
PLZ = 0.4                                # its level over the terrain pad
RAMP = [(50.0, -7.0, None), (48.5, 9.0, 8.6), (38.5, 20.0, 14.4), (23.0, 23.0, 20.0), (8.0, 21.5, 24.6)]
RW = 4.6                                 # the ramp's half width
LR, LT = Vector((4.0, 24.0, 24.6)), Vector((-6.6, -2.0, 31.6))   # the howling rock: root and tip (top surface)
POOL = (-27.5, 4.0, 5.6, 4.6)
DENS = [(-14.0, 9.0, 0.06, 10.6, 13.0, 11), (20.0, 8.0, -0.12, 8.2, 7.2, 12), (-41.0, 9.5, 0.55, 7.8, 6.8, 13)]
ELITE = (-5.0, -9.0)                      # the middle of the Elite's circle: free, trodden
LOOK = (5.9, 10.8)                        # the pack leader's rock, at that circle's edge
STREAM = [(-24.8, 15.3, 2.5), (-26.0, 12.4, 1.75), (-26.7, 9.8, 1.6), (-27.2, 7.6, 1.9)]     # from the fall's basin to the pool: x, y, half width
GATE = [(-12.5, -48.5), (12.5, -49.5)]
PATHS = [   # trodden dirt: points, half width
    ([(0, -61.5), (0.6, -52), (-0.5, -43), (0, -35)], 3.0),
    ([(-6, -10), (-10.5, -2), (-13.8, 5), (-14.3, 12.5)], 2.5),
    ([(6, -9), (13, 0), (19, 5), (20.3, 12)], 1.9),
    ([(15, -20), (30, -18), (42, -14), (50, -6.5)], 2.0),
    ([(-14, -24), (-30, -24), (-46, -20), (-60.5, -17)], 1.7),
    ([(-24, -23.5), (-35, -12), (-39.5, 2), (-41, 9), (-43, 12.5)], 1.7),
    ([(-13, -14), (-19, -7), (-22.5, -2.5)], 1.3),
    ([(-2, -12), (1.5, -4), (4.2, 3.6)], 2.2),
]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def outline(a):
    k = 1 + 0.025 * math.sin(3 * a + 1.1) + 0.02 * math.sin(5 * a + 0.4) - 0.02
    return RX * k * math.cos(a), RY * k * math.sin(a)


def edge(x, y):
    """0 in the middle, 1 on the outline."""
    a = math.atan2(y / RY, x / RX)
    ox, oy = outline(a)
    return math.hypot(x, y) / math.hypot(ox, oy)


def land(x, y):
    """The grass: a flat plaza, banks round the bowl open to the north gate and low before the dens, falling to 0."""
    d = math.hypot(x - PX, y - PY)
    off = abs(math.degrees(math.atan2(x - PX, -(y - PY))))       # 0 = towards the gate
    bank = smooth((d - 21) / 17) * smooth((off - 14) / 26) * (6.0 + 1.6 * math.sin(x * 0.11 + 1) * math.cos(y * 0.09))
    tor = smooth((y + 6) / 10) * (1 - smooth((abs(x + 2) - 46) / 8))
    bank *= 1 - 0.86 * tor
    f = smooth((1 - edge(x, y)) / 0.26)
    q = trod(x, y)
    sunk = 0.22 * smooth((0.6 - q) / 1.6)             # the runs lie a little under the grass
    z = PLZ - sunk + (bank + 0.35 * smooth((d - 20) / 8) * math.sin(x * 0.4) * math.cos(y * 0.37)) * f - 0.95 * (1 - smooth((1 - edge(x, y)) / 0.05))
    s = stream_d(x, y)
    if s < 4:                                         # the stream's bed and its low banks
        z = level(y) - 0.8 if s < -0.1 else min(z, level(y) + 0.22 + 0.45 * max(0, s))
    return z


def level(y):
    """The water's level along the stream: the basin, a little fall, the pool."""
    return 0.19 + 0.75 * smooth((y - 9.2) / 2.4)


def stream_d(x, y):
    """How far out of the stream a point is (negative: in it)."""
    best = 1e9
    for a, b in zip(STREAM, STREAM[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - a[0] - dx * t, y - a[1] - dy * t) - a[2] - (b[2] - a[2]) * t)
    return best


def dseg(px, py, pts):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - ax - dx * t, py - ay - dy * t))
    return best


def in_pool(x, y, pad=0.0):
    return ((x - POOL[0]) / (POOL[2] + pad)) ** 2 + ((y - POOL[1]) / (POOL[3] + pad)) ** 2 < 1


LAND = None


def bvh(groups=None, skip=()):
    vs, fs = [], []
    for g, mats in BM.items():
        if (groups and g not in groups) or g in skip:
            continue
        for b in mats.values():
            b.verts.index_update()
            o = len(vs)
            vs += [v.co.copy() for v in b.verts]
            fs += [[o + v.index for v in f.verts] for f in b.faces]
    return BVHTree.FromPolygons(vs, fs)


def top(tree, x, y, z0=90.0):
    h = tree.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))
    return h[0].z if h[0] else None


def gz(x, y):
    z = top(LAND, x, y)
    return z if z is not None else 0.0


def run_line(pts, step=2.4):
    """Catmull-Rom through a run's points, a sample about every `step` studs."""
    P = [Vector(p) for p in pts]
    E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(E) - 2):
        m = max(2, int((E[i + 1] - E[i]).length / step))
        for k in range(m):
            t = k / m
            a, b, c, d = E[i - 1], E[i], E[i + 1], E[i + 2]
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


RUNS = []


def trod(x, y):
    """How far out of the trodden earth a point is (negative: in it): the plaza's bare middle, the runs."""
    if not RUNS:
        RUNS.extend(([tuple(p) for p in run_line(pts)], hw) for pts, hw in PATHS)
    a = math.atan2(y - PY, x - PX)
    best = math.hypot((x - PX), (y - PY) * 1.08) - PR * (0.70 + 0.07 * math.sin(3 * a + 1) + 0.05 * math.sin(5 * a))
    for line, hw in RUNS:
        best = min(best, dseg(x, y, line) - hw * (0.9 + 0.22 * math.sin(x * 0.7 + y * 0.9)))
    return best + 3.4 * smooth((edge(x, y) - 0.86) / 0.12)     # a run is lost in the grass at the model's edge


def ground():
    """One mesh: the grass, and the trodden earth painted into it (finer triangles along its edges, three tones from the
    bare earth out to the grass), so nothing lies over the ground."""
    global G, LAND
    G = 'murawa'
    rr = random.Random(3)
    n = 64
    pts, near = [], {}

    def put(x, y, gap):
        """a point, unless one stands nearer than `gap`"""
        i, j = int(x // 3), int(y // 3)
        if any(math.hypot(x - p[0], y - p[1]) < gap for a in (-1, 0, 1) for b in (-1, 0, 1) for p in near.get((i + a, j + b), ())):
            return
        near.setdefault((i, j), []).append((x, y))
        pts.append((x, y))
    for i in range(n):
        put(*outline(2 * math.pi * i / n), 0.1)
    for k, pad in ((14, 0.9), (12, -0.6)):      # the pool's bowl
        for i in range(k):
            a = 2 * math.pi * i / k
            put(POOL[0] + (POOL[2] + pad) * math.cos(a), POOL[1] + (POOL[3] + pad) * math.sin(a), 0.1)
    put(POOL[0], POOL[1], 0.1)

    def ok(x, y):
        return edge(x, y) < 0.955 and not in_pool(x, y, 1.8) and stream_d(x, y) > 1.6
    trod(0, 0)
    for i, (x, y, w) in enumerate(STREAM):                                 # the stream's bed and banks
        j = min(i + 1, len(STREAM) - 1)
        for t in (0, 0.5) if j > i else (0,):
            c = Vector((x, y)).lerp(Vector(STREAM[j][:2]), t)
            q = Vector(STREAM[j][:2]) - Vector(STREAM[max(0, j - 1)][:2])
            nn = Vector((-q.y, q.x)).normalized()
            hw = w + (STREAM[j][2] - w) * t
            for k in (0, hw - 0.12, 0.12 - hw, hw + 0.25, -hw - 0.25, hw + 1.5, -hw - 1.5):
                if not in_pool(*(c + nn * k), 1.0):
                    put(*(c + nn * k), 0.3)
    for a in (0.5, 1.1, 1.7, 2.3, 2.9):
        for q in (2.38, 2.75, 4.0):
            put(STREAM[0][0] + q * math.cos(a), STREAM[0][1] + q * math.sin(a), 0.3)
    for line, hw in RUNS:                       # both edges of a run, a line outside each, its middle
        for i, p in enumerate(line):
            p, q = Vector(p), Vector(line[min(i + 1, len(line) - 1)]) - Vector(line[max(i - 1, 0)])
            nn = Vector((-q.y, q.x)).normalized()
            for w in (hw, -hw, hw + 1.5, -hw - 1.5, 0):
                c = p + nn * (w + rr.uniform(-0.3, 0.3))
                if ok(*c):
                    put(c.x, c.y, 1.25)
    for q, k in ((0.62, 26), (0.74, 30), (0.87, 30), (1.02, 30)):         # the plaza's earth and its worn rim
        for i in range(k):
            a = 2 * math.pi * (i + rr.uniform(-0.3, 0.3)) / k
            r = PR * (q + 0.07 * math.sin(3 * a + 1) + 0.05 * math.sin(5 * a)) + rr.uniform(-0.4, 0.4)
            put(PX + r * math.cos(a), PY + r / 1.08 * math.sin(a), 1.5)
    st = 5.0
    for i in range(-14, 15):
        for j in range(-15, 16):
            x = i * st + (j % 2) * st / 2 + rr.uniform(-1.1, 1.1)
            y = j * st * 0.9 + rr.uniform(-1.0, 1.0)
            if ok(x, y):
                put(x, y, 2.5)
    v2, _, tr, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-4)
    zs = [land(p.x, p.y) if not in_pool(p.x, p.y, 0.2) else -0.6 for p in v2]
    for t in tr:
        P = [Vector((v2[i].x, v2[i].y, zs[i])) for i in t]
        c = (P[0] + P[1] + P[2]) / 3
        if (P[1] - P[0]).cross(P[2] - P[0]).z < 0:
            P.reverse()
        if (P[1] - P[0]).cross(P[2] - P[0]).length < 0.02:
            continue
        k = math.sin(c.x * 0.09 + 0.7) + math.sin(c.y * 0.12 - 0.4) + rr.uniform(-0.45, 0.45)
        m = 'trawa3' if k > 0.6 else 'trawa' if k > -0.7 else 'trawa2'
        q = trod(c.x, c.y) + rr.uniform(-0.25, 0.25)
        rim = math.hypot(c.x - PX, c.y - PY) - PR
        if q < 0:
            m = 'ziemia2' if math.sin(c.x * 0.33 + 1.2) * math.cos(c.y * 0.29) + rr.uniform(-0.3, 0.3) > 0.42 else 'ziemia'
        elif q < 0.95:
            m = 'wygon2'
        elif q < 2.1 or rim + rr.uniform(-1.2, 0.8) < 0:
            m = 'wygon'
        if in_pool(c.x, c.y, 0.2) or stream_d(c.x, c.y) < 0.1:
            m = 'ziemia2'
        b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
        b.faces.new([b.verts.new(p) for p in P])
    LAND = bvh(['murawa'])
    G = 'skraj'                                 # the sheet's edge closed down into the terrain
    for i in range(n):
        q = [outline(2 * math.pi * (i + e) / n) for e in (0, 1)]
        a, b = [(x, y, land(x, y)) for x, y in q]
        poly('trawa', [(q[0][0] * 1.012, q[0][1] * 1.012, a[2] - 1.3), (q[1][0] * 1.012, q[1][1] * 1.012, b[2] - 1.3), b, a])


def lookout():
    """The pack leader's rock at the edge of the Elite's circle: a raised, worn slab with two broken steps up to it, a clawed
    stone leaning over it, behind it a boulder with the skull of a great stag."""
    global G
    G = 'skala_wodza'
    rr = random.Random(66)
    x0, y0 = LOOK
    for (cx, cy, rx, ry, m, z, n) in ((-0.5, 0.2, 3.7, 2.8, 'skala3', 2.36, 7), (3.3, 0.2, 1.9, 2.5, 'skala2', 1.95, 5), (-0.6, -3.0, 2.3, 1.5, 'skala', 1.58, 5), (-2.4, -4.3, 2.3, 1.35, 'skala2', 0.80, 5), (-4.2, -0.7, 1.3, 1.9, 'skala2', 1.3, 5)):
        t0 = rr.uniform(0, 1)
        P = []
        for i in range(n):
            a = 2 * math.pi * (i + rr.uniform(-0.24, 0.24)) / n + t0
            k = rr.uniform(0.95, 1.18)
            q = [(x0 + cx + rx * k * e * math.cos(a), y0 + cy + ry * k * e * math.sin(a)) for e in (1, 1.06, 1.10)]
            P += [(*q[0], PLZ + z), (*q[1], PLZ + z * rr.uniform(0.62, 0.8)), (*q[2], gz(*q[2]) - 0.5)]
        hull(m, P)
    T = bvh(['skala_wodza'])
    drape('mech', T, x0 - 3.0, y0 + 1.2, 1.1, 67)
    # the clawed stone
    hull('skala3', [(x0 + 4.4 + a, y0 + 2.7 + b, -0.6) for a, b in ((-1.7, -1.0), (1.6, -1.2), (2.1, 0.7), (-1.5, 1.0))] + [(x0 + 3.0 + a, y0 + 2.0 + b, 5.2 + c) for a, b, c in ((-1.7, -0.9, 0), (1.5, -1.1, 0.3), (1.8, 0.7, 0), (-1.5, 0.8, 0))] +
         [(x0 + 2.0 + a, y0 + 1.7 + b, 9.0 + c) for a, b, c in ((-1.2, -0.5, 0.9), (0.5, -0.7, -0.8), (0.8, 0.4, -1.1), (-1.0, 0.5, 0.6))])      # it leans over his place
    shard(x0 + 5.9, y0 + 2.6, 1.1, 1.0, 3.6, (0.7, -0.4), 0.35, 673, 5, 0.8, z0=-0.8)
    T = bvh(['skala_wodza'])
    rake('skala_c', (x0 + 1.5, y0, 7.6), (0.56, 0, -0.05), (0.95, 0, -3.6), (0, -1, 0.1), 4, 0.16, T)
    rake('skala_c', (x0 + 4.3, y0, 3.9), (0.36, 0, 0.0), (-0.9, 0, -1.3), (0, -1, 0.1), 3, 0.10, T)
    # the skull
    rock('skala2', (x0 - 2.0, y0 + 4.3, 2.3), (2.4, 1.9, 4.2), 674, 15)
    T = bvh(['skala_wodza'])
    G = 'kosci'
    stag_skull((x0 - 2.0, y0 + 2.5, PLZ + 5.9), 2.0, -0.30)


def drape(m, T, x, y, r, seed, n=9):
    """A patch (moss) lying on whatever is under it: every point of it found by a ray, its rim let into the rock."""
    rr = random.Random(seed)
    z0 = top(T, x, y)
    if z0 is None:
        return
    R = [[], []]
    for i in range(n):
        a = 2 * math.pi * i / n
        k = r * rr.uniform(0.7, 1.15)
        while k > 0.2:                      # it stops short of an edge
            z = top(T, x + k * math.cos(a), y + k * math.sin(a))
            if z is not None and abs(z - z0) < 0.9 * k + 0.2:
                break
            k *= 0.8
        for e, (q, h) in enumerate(((1.0, -0.06), (0.66, 0.17))):
            px, py = x + k * q * math.cos(a), y + k * q * math.sin(a)
            R[e].append((px, py, (top(T, px, py) or z0) + h))
    for i in range(n):
        j = (i + 1) % n
        poly(m, [R[0][i], R[0][j], R[1][j], R[1][i]])
        poly(m, [R[1][i], R[1][j], (x, y, z0 + 0.2)])


# ---------------------------------------------------------------- the tor
DIP = (0.20, 0.10)       # the strata's common dip: every bed rises towards +x and the back


def shard(cx, cy, rx, ry, h, lean=(0, 0), taper=0.4, seed=0, layer=7.0, cut=0.7, cut_a=None, z0=-1.5, rz=None, cap=None, tone=None):
    """One leaning rock fin of 2-5 tilted beds: an angular, flattened cross-section, the top broken off aslant."""
    rr = random.Random(seed)
    n = rr.choice((5, 6, 6))
    rz = rr.uniform(-0.5, 0.5) if rz is None else rz
    cz, sz = math.cos(rz), math.sin(rz)
    base = []
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.27, 0.27)) / n + 0.4
        k = rr.uniform(0.86, 1.14)
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        base.append((x * cz - y * sz, x * sz + y * cz))
    cut_a = rr.uniform(0, 6.28) if cut_a is None else cut_a

    def ring(zz, s=1.0, flat=False, jit=0.04, o=(0, 0)):
        u = max(0.0, zz) / h
        q = (1 - taper * u ** 1.2) * s
        out = []
        for x, y in base:
            j = rr.uniform(1 - jit, 1 + jit)
            X, Y = x * q * j, y * q * j
            tilt = 0 if flat else DIP[0] * X + DIP[1] * Y
            out.append(Vector((cx + lean[0] * u + X + o[0], cy + lean[1] * u + Y + o[1], zz + tilt)))
        return out
    z, k = z0, 0
    tones = ['skala', 'skala2', 'skala3', 'skala']
    prev = None
    while True:
        z1 = z + layer * rr.uniform(0.65, 1.4) * (1.3 if k == 0 else 1)
        last = h - z1 < layer * 0.55
        o = (rr.uniform(-0.45, 0.45), rr.uniform(-0.45, 0.45)) if k else (0, 0)
        s0 = rr.uniform(0.95, 1.05)
        lo = ring(z - 0.5, s0, k == 0, o=o)
        m = tone if tone and rr.random() < 0.6 else rr.choice(tones)
        if last:
            hi = ring(h, s0 * 0.97, o=o)
            if prev and not cap:
                m = tone0                   # the broken tip grows out of the bed under it: no edge hanging over
                lo = [p - Vector((0, 0, 0.6)) for p in prev]
                q = (1 - taper) / (1 - taper * (max(0.0, z) / h) ** 1.2) * 0.96
                c0 = sum(prev, Vector()) / n
                up = Vector((0.45 * lean[0] * (h - z) / h, 0.45 * lean[1] * (h - z) / h, h - z))
                hi = [c0 + (p - c0) * q + up for p in prev]
            c = sum(hi, Vector()) / n
            if cap:
                hull(m, lo + hi)
                hull(cap, [c + (p - c) * rr.uniform(0.84, 1.03) - Vector((0, 0, 0.5)) for p in hi] + [c + (p - c) * 0.7 + Vector((0, 0, 0.5)) for p in hi])
            else:
                R_ = max(rx, ry) * (1 - taper)
                for p in hi:
                    t = ((p.x - c.x) * math.cos(cut_a) + (p.y - c.y) * math.sin(cut_a)) / max(0.1, R_)
                    p.z += (t - 1) * cut * R_ + rr.uniform(-0.3, 0.3)
                hull(m, lo + [p for p in hi if p.z > z + 0.3])
            return
        hi = ring(z1, s0 * rr.uniform(0.94, 1.0), o=o)
        hull(m, lo + hi)
        prev, tone0 = hi, m
        # the weathered joint between two beds: a thin dark course set a little back
        c = sum(hi, Vector()) / n
        hull('skala_c', [c + (p - c) * 0.95 + Vector((0, 0, d)) for p in hi for d in (-0.5, 0.7)])
        z, k = z1 + 0.25, k + 1


def crag(cx, cy, rx, ry, h, lean=(0, 0), taper=0.4, seed=0, layer=7.0, cap=None, sats=5, cut=0.8, front=True, ca=None):
    """A fang of the tor: a main fin and lower fins broken off round its foot, mostly on the side one sees."""
    rr = random.Random(seed * 13 + 1)
    shard(cx, cy, rx, ry, h, lean, taper, seed, layer, cut, cut_a=rr.uniform(0.6, 2.4) if ca is None else ca, cap=cap)
    for k in range(sats):
        if front:
            a = -math.pi / 2 + (k - (sats - 1) / 2) * (4.2 / max(1, sats - 1)) + rr.uniform(-0.25, 0.25)
        else:
            a = math.pi / 2 + (k - (sats - 1) / 2) * 1.1
        q = rr.uniform(0.72, 0.95)
        s = rr.uniform(0.36, 0.56)
        hh = h * (0.40 + 0.47 * ((k * 2 + seed) % sats) / max(1, sats - 1)) * rr.uniform(0.92, 1.06)
        ca, sa = math.cos(a), math.sin(a)
        shard(cx + rx * q * ca, cy + ry * q * sa, rx * s, ry * s * 0.9, hh, (lean[0] * 0.55 - ca * rx * 0.24, lean[1] * 0.55 - sa * ry * 0.24),
              0.42, seed * 31 + k, layer * 1.1, 1.0, cut_a=a + math.pi + rr.uniform(-0.7, 0.7), rz=a + math.pi / 2 if k % 2 else None)


def tor():
    global G
    G = 'turnia'
    crag(6, 41, 12.5, 10, 61, (-3, -3), 0.56, 101, 10, 'mech', 8, 1.6)
    for k, (x, y, rx, ry, h, ca) in enumerate(((-2.5, 34.5, 4.2, 3.6, 53, 0.3), (12.5, 35.5, 4.4, 3.4, 48, 2.4), (6.0, 32.5, 4.0, 3.0, 40, 1.5), (14.0, 41.5, 4.2, 4.2, 56, 3.3), (-4.5, 42.5, 4.0, 4.4, 58, 0.0))):
        shard(x, y, rx, ry, h, ((3 - x) * 0.12, 0.6), 0.55, 1400 + k, 10.5, 2.3, cut_a=ca)
    for k, (x, y, rx, ry, h, ca) in enumerate(((-2.2, 36.2, 2.6, 3.0, 64, 0.5), (7.4, 35.6, 2.7, 2.4, 59, 2.6), (6.6, 41.5, 3.0, 2.6, 66, 3.9), (1.6, 33.4, 3.2, 2.0, 54, 1.4), (-1.0, 41.6, 2.2, 2.4, 61, -0.6))):
        shard(x, y, rx, ry, h, (0, 0), 0.5, 1450 + k, 8.5, 1.9, cut_a=ca, z0=36)
    # a snapped fang: a broad stump, splinters standing at its broken edge
    crag(-13, 40, 9.5, 8.5, 44, (-6, -3), 0.36, 102, 10, None, 6, 0.45)
    for k, (x, y, r, h, lx, ca) in enumerate(((-21.4, 37.5, 3.2, 50, -1.0, 3.6), (-15.6, 40.0, 2.5, 47, 0.6, 0.4))):
        shard(x, y, r, r * 1.2, h, (lx, 0), 0.55, 1500 + k, 8, 2.4, cut_a=ca, z0=34)
    # a split one: two halves leaning apart from one foot
    crag(18.6, 42, 5.4, 7.6, 50, (0.5, -2.5), 0.60, 103, 9.5, None, 3, 2.4)
    crag(26.6, 41, 5.4, 7.6, 39, (10.5, -4), 0.55, 1031, 8.5, None, 3, 2.0)
    shard(22.5, 41.5, 5.0, 6.5, 19, (0.8, -1), 0.25, 1032, 8, 0.4)
    crag(-5, 29, 10.5, 7.5, 21, (-1, -1.5), 0.2, 104, 6.5, None, 0, 0.25)
    crag(9, 51, 10, 6.5, 28, (2, 1), 0.45, 107, 7, None, 3, front=False)
    crag(-13, 51, 8, 6, 23, (-2, 1), 0.45, 109, 6.5, None, 3, front=False)
    G = 'skrzydla'
    crag(-28, 35, 8.5, 8, 45, (-17, -6), 0.62, 111, 9, None, 5, 1.5, ca=0.2)          # one leaning far out
    crag(-41, 27, 7.5, 7, 30, (-8, -2), 0.58, 112, 8, None, 4, 2.0)
    crag(-53, 18, 5.5, 5.5, 18, (-6, -1), 0.55, 113, 6, None, 3, 1.7)
    crag(-23, 24, 8.5, 6.5, 15.5, (-1.5, -1), 0.3, 114, 5.5, 'mech', 0)
    crag(38, 38, 8, 7.5, 27, (4, -1), 0.30, 115, 8.5, None, 4, 0.5)           # a second snapped one
    shard(43.0, 38.5, 3.0, 3.4, 33, (1.5, 0), 0.5, 1151, 8, 2.2, cut_a=0.3, z0=19)
    crag(51, 27, 6, 6, 25, (7, 0), 0.58, 116, 7, None, 3, 1.9)
    crag(-33, 46, 7.5, 6, 16, (-3, 2), 0.45, 117, 5.5, None, 2, front=False)
    crag(28, 51, 8, 5.5, 17, (2, 2), 0.45, 118, 5.5, None, 2, front=False)
    crag(44, 45, 6, 5, 11, (3, 1), 0.4, 119, 5, 'mech', 2, front=False)
    # fallen slabs and boulders at the foot
    G = 'glazy'
    rr = random.Random(130)
    for k, (x, y, s) in enumerate(((-31, 13.5, 2.0), (-4.0, 14.5, 1.5), (31.5, 9, 2.4), (35, 5, 1.2), (-52, 6, 2.4),
                                   (-48, 1, 1.2), (57, 12, 2.6), (59, 5, 1.4), (-59, 25, 2.6), (53, 36, 2.6), (-46, 38, 3.0), (-20, 57, 2.2),
                                   (17, 57.5, 1.8), (38, 52, 1.8), (-34, -33, 2.0), (-31, -36, 1.1), (35, -36, 2.4), (38, -33, 1.2),
                                   (46, -28, 2.0), (-56, -28, 2.2), (-26, -51, 1.4), (27, -51, 1.6), (27.5, -9, 1.9), (24.5, -11.5, 0.9))):
        m = ('skala', 'skala2', 'skala3')[k % 3]
        z = gz(x, y)
        rock(m, (x, y, z + s * 0.35), (s * 1.25, s, s * rr.uniform(0.8, 1.15)), 500 + k, 12, 0.5)
        if s > 1.8:
            tp = top(bvh(['glazy']), x, y)       # moss on its real top
            blob('mech', (x, y, tp - 0.12), (s * 0.55, s * 0.45, 0.32), 560 + k, 9)
    # the natural gate: two leaning stones with smaller ones at their feet
    for k, (x, y) in enumerate(GATE):
        sg = -1 if x < 0 else 1
        gatestone(x + sg * 2.2, y, 3.7 if k == 0 else 3.9, 3.2, 14 if k == 0 else 11.5, sg, 580 + k)
        shard(x + sg * 3.4, y + 1.2, 2.6, 2.4, 7.5 if k == 0 else 6, (sg * 1.6, 0.4), 0.35, 584 + k, 5, 1.0, cut_a=math.pi if sg > 0 else 0, z0=gz(x, y) - 1.5)
        rock('skala2', (x + sg * 6.4, y + 2.6, gz(x, y) + 0.8), (2.0, 1.7, 1.8), 590 + k, 12, 0.5)
        rock('skala3', (x + sg * 3.8, y - 4.4, gz(x, y) + 0.4), (1.4, 1.1, 1.1), 592 + k, 11, 0.5)


def seam(m, T, P, out, w):
    """A dark line cut into the rock along the points P: each of its corners lies on the face under it, so it neither stands
    off the stone nor crosses a gap. Pointed at both ends."""
    out = Vector(out).normalized()
    P = [Vector(p) for p in P]

    def on(p):
        h = T.ray_cast(p + out * 6, -out, 12)
        return h[0] if h[0] else None
    E = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        s = d.cross(out).normalized()
        h = 0.0 if i in (0, len(P) - 1) else w * (1.0 if i % 2 else 0.8)
        q = [on(p + s * h * sg) for sg in (-1, 1)]
        if None in q or E and abs((q[0] - E[-1][0]).dot(out)) > 0.55 * (q[0] - E[-1][0]).length + 0.1:
            return
        E.append([v + out * 0.035 for v in q])
    for i in range(len(E) - 1):
        for t in ((E[i][0], E[i][1], E[i + 1][1]), (E[i][0], E[i + 1][1], E[i + 1][0])):
            nn = (t[1] - t[0]).cross(t[2] - t[0])
            if nn.length > 1e-4:
                poly(m, t if nn.dot(out) > 0 else (t[0], t[2], t[1]))


def gatestone(x, y, rx, ry, h, sg, seed):
    """A stone of the gate: three beds of three greys, each set a little back from the one under it (a ledge with moss), the
    top broken along the stone's own lean; cracks, and the pack's claw marks cut into the flat face of the middle bed."""
    rr = random.Random(seed)
    z0 = gz(x, y)
    base = [(-0.82, -0.86), (0.62, -1.0), (1.12, -0.12), (0.60, 0.95), (-0.70, 0.92), (-0.93, 0.12)]
    base = [(px * sg * rr.uniform(0.95, 1.05), py) for px, py in base]
    lean = (sg * 2.8, 1.5)

    def ring(u, s, tilt=0.0):
        q = (1 - 0.36 * u) * s
        return [Vector((x + lean[0] * u + px * rx * q, y + lean[1] * u + py * ry * q, z0 + h * u + tilt * px * sg)) for px, py in base]
    A = ring(-0.12, 1.10), ring(0.33, 1.06, 0.35)
    B = ring(0.28, 0.93, 0.35), ring(0.74, 0.95, 0.5)
    C = ring(0.70, 0.80, 0.5), ring(1.0, 0.78)
    for p in C[1]:                          # broken aslant, highest on the side it leans to
        p.z += ((p.x - x - lean[0]) * sg * 0.72 - 0.35 * (p.y - y - lean[1])) - 0.4
    hull('skala2', A[0] + A[1])
    hull('skala', B[0] + B[1])
    hull('skala3', C[0] + C[1])
    # a splinter split off its outer flank, a paler slab against its foot
    hull('skala3', [Vector((x + sg * a, y + b, z0 + c)) for a, b, c in ((2.9, -2.3, -0.8), (5.2, -1.7, -0.8), (4.9, 0.9, -0.8), (3.0, 0.8, -0.8), (3.9, -1.5, h * 0.50), (4.8, -1.0, h * 0.42), (4.7, 0.4, h * 0.45), (3.9, 0.2, h * 0.56))])
    hull('skala_j', [Vector((x - sg * a, y + b, z0 + c)) for a, b, c in ((0.9, -4.2, -0.6), (2.9, -3.8, -0.6), (3.1, -1.4, -0.6), (0.7, -1.8, -0.6), (1.3, -3.5, h * 0.17), (2.6, -3.2, h * 0.12), (2.6, -1.6, h * 0.19), (1.0, -1.8, h * 0.23))])
    T = bvh(['glazy'])
    f = lambda u, v: Vector((x + lean[0] * u + sg * v, y - 4, z0 + h * u))  # noqa: E731
    # claw marks: one paw's long sweep down the middle bed, always clear of its upper edge
    n = 4
    for k in range(n):
        v0, v1 = -1.35 + 0.62 * k, -1.95 + 0.62 * k
        u0, u1 = 0.665 - 0.02 * abs(k - 1.4), 0.40 + 0.035 * abs(k - 1.2)
        seam('skala_c', T, [f(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t + 0.12 * math.sin(3 * t)) for t in (0, 0.22, 0.6, 1)], (0, -1, 0), 0.17)
    # cracks: down the lowest bed and the top
    for u0, v0, u1, v1 in ((0.29, 0.7, 0.02, 0.1), (0.97, 0.45, 0.78, -0.2), (0.60, 1.55, 0.36, 1.75)):
        seam('skala_c', T, [f(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t + (0.22 if i % 2 else -0.16)) for i, t in enumerate((0, 0.3, 0.55, 0.8, 1))], (0, -1, 0), 0.10)
    for R_, i, j, r in ((A[1], 0, 1, 1.0), (A[1], 5, 0, 0.8), (B[1], 1, 2, 0.8), (B[1], 0, 1, 0.55)):     # moss along the ledges
        p, q = R_[i], R_[j]
        c = p.lerp(q, rr.uniform(0.35, 0.6))
        c += (sum(R_, Vector()) / 6 - c).normalized() * 0.22
        a = math.atan2((q - p).y, (q - p).x)
        blob('mech', c + Vector((0, 0, 0.02)), (r * 1.25, 0.42, 0.26), seed + i, 9, (0, 0, a))
    top_ = [p + (sum(C[1], Vector()) / 6 - p) * 0.12 for p in C[1]]
    hull('mech', [p + Vector((0, 0, 0.16)) for p in top_] + [p - Vector((0, 0, 0.35)) for p in top_])


def howling_rock():
    """The ledge: one tapering overhang growing out of the crag's face, deep and broad at its root, thin at its broken tip."""
    global G
    G = 'skala_wycia'
    d = (LT - LR)
    f = Vector((d.x, d.y, 0)).normalized()
    s = Vector((-f.y, f.x, 0))
    rr = random.Random(150)

    def P(u, v, dz):
        """u along (0 root .. 1 tip), v across in studs, dz from the top plane."""
        p = LR + d * u + s * v
        return Vector((p.x, p.y, p.z + dz))
    S = []
    for i, (u, wl, wr, t) in enumerate(((-0.16, 8.2, 7.8, 20.0), (0.0, 7.8, 7.3, 17.5), (0.16, 7.0, 7.1, 13.6), (0.33, 6.9, 6.3, 10.2), (0.50, 6.0, 6.4, 7.4), (0.67, 6.1, 5.5, 5.0), (0.82, 5.2, 5.4, 3.3), (0.94, 4.9, 4.3, 2.0), (1.05, 3.1, 1.3, 1.0))):
        j = lambda a: rr.uniform(-a, a)  # noqa: E731
        k = 0.6 + 0.07 * t
        t *= 1.10 if i % 2 else 0.92         # beds broken off one after another
        e = -0.05 if i == 8 else 0.0         # the tip is broken aslant
        S.append([P(u + e, wl, 0), P(u - 2 * e, wl * 0.1, 0), P(u, -wr, 0),
                  P(u + j(0.02), -wr - 0.7 * (t > 1.5), -0.24 * t + j(0.05) * t), P(u + j(0.03), -wr * 0.80 + j(k), -0.58 * t + j(0.06) * t), P(u + j(0.02), -wr * 0.28 + j(k), -0.96 * t),
                  P(u + j(0.03), wl * 0.42 + j(k), -0.88 * t + j(0.05) * t), P(u + j(0.02), wl * 0.92 + j(0.5 * k), -0.46 * t + j(0.06) * t), P(u, wl + 0.6 * (t > 1.5), -0.16 * t)])
    n = len(S[0])
    for i in range(len(S) - 1):
        c = (sum(S[i], Vector()) + sum(S[i + 1], Vector())) / (2 * n)
        for k in range(n):
            q = (S[i][k], S[i][(k + 1) % n], S[i + 1][(k + 1) % n], S[i + 1][k])
            m = ('skala3', 'skala3', 'skala', 'skala3', ('skala_j', 'skala', 'skala3')[i % 3], ('skala3', 'skala_j', 'skala')[i % 3], ('skala', 'skala3', 'skala_j')[i % 3], 'skala3', 'skala3')[k]     # beds of three greys, paler underneath
            for t in (((0, 1, 2), (0, 2, 3)) if (i + k) % 2 else ((0, 1, 3), (1, 2, 3))):
                p3 = [q[e] for e in t]
                nn = (p3[1] - p3[0]).cross(p3[2] - p3[0])
                if k in (2, 8) and nn.dot(s) * (1 if k == 8 else -1) < 0 or 2 < k < 8 and nn.dot(sum(p3, Vector()) / 3 - c) < 0 or k < 2 and nn.z < 0:
                    p3.reverse()
                poly('skala' if m == 'skala3' and k > 1 and rr.random() < 0.25 else m, p3)
    nn = S[-1]
    a = sum(nn, Vector()) / n
    for k in range(n):
        p3 = [nn[k], nn[(k + 1) % n], a + f * 0.25]
        if (p3[1] - p3[0]).cross(p3[2] - p3[0]).dot(f) < 0:
            p3.reverse()
        poly('skala_j' if k > 2 else 'skala3', p3)
    for (u, v, w, q, t) in ((0.50, -3.6, 1.6, 0.13, 3.6), (0.70, 2.4, 1.5, 0.12, 2.6), (0.74, -3.4, 1.1, 0.10, 2.2), (0.36, 3.2, 1.9, 0.10, 4.2), (0.60, -0.6, 1.5, 0.09, 3.4)):
        # broken blocks standing out of its underside along the beds
        h = (17.5 * (1 - u) ** 1.35 + 1.0) * 0.62
        hull('skala_j' if v > 0 else 'skala3', [P(u + e * q, v + g * w, -h + b * t * 0.5) for e in (-1, 1) for g in (-1, 1) for b in (-1 + 0.35 * (e > 0), 1)])
    hull('skala', [p - Vector((0, 0, 0.07)) for p in S[-2] + S[-1]])        # the tip's core
    # buttresses of the crag run up into it
    for (u, v, r, h, m) in ((0.20, 4.6, 2.5, 5.6, 'skala2'), (0.22, -4.4, 2.7, 6.5, 'skala'), (0.33, 0.6, 2.2, 8.8, 'skala')):
        p, q = P(u, v, -h), P(-0.10, v * 1.2, -h - 11)
        limb(m, q, p + (p - q) * 0.12, r * 1.7, r * 0.55, 6)
    T = bvh(['skala_wycia'])
    for (u0, v0, u1, v1, w) in ((0.96, 0.6, 0.62, 1.8, 0.16), (0.84, -2.6, 0.44, -1.4, 0.20), (0.66, 1.7, 0.30, 2.6, 0.22), (0.56, -2.2, 0.22, -3.8, 0.20), (0.90, 2.8, 0.60, 4.2, 0.13)):    # cracks run up its underside
        seam('skala_c', T, [P(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t + (0.45 if i % 2 else -0.35), -8) for i, t in enumerate((0, 0.2, 0.4, 0.6, 0.8, 1))], Vector((0, 0, -1)) + f * 0.45, w)
    for (u, sg, r) in ((0.30, 1, 1.7), (0.52, -1, 1.5), (0.70, 1, 1.3), (0.88, -1, 1.0), (0.12, -1, 1.8)):      # moss hanging over its rims
        w = {0.30: 6.9, 0.52: 6.3, 0.70: 6.0, 0.88: 4.8, 0.12: 7.2}[u]
        hull('mech', [P(u + a * r / 27, sg * (w + b), c) for a, b, c in ((-1, -0.9, 0.02), (1, -0.9, 0.02), (-1.1, 0.55, 0.05), (1.1, 0.5, 0.05), (0, -1.0, 0.16), (-0.7, 0.95, -0.7 * r), (0.6, 0.9, -1.0 * r), (0.1, 0.95, -1.5 * r), (0, 0.2, -1.3 * r))])
    for (u, v, r) in ((0.10, 5.9, 1.9), (0.42, -5.0, 1.5), (0.60, 4.9, 1.3)):      # moss at its edges, never on the walking line
        p = P(u, v, 0.0)
        drape('mech', T, p.x, p.y, r, int(100 * u))


def ramp():
    """The natural way up: broad rock beds stepping along the tor's east side; over them one skin of turf with the worn path
    painted into it from the ground to the Howling Rock."""
    global G
    G = 'rampa'
    rr = random.Random(170)
    pts = [Vector((x, y, gz(x, y) + 0.1 if z is None else z)) for x, y, z in RAMP]
    pts.append(Vector((LR.x, LR.y, LR.z)))
    dirs = []
    for i in range(len(pts)):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t.z = 0
        t.normalize()
        dirs.append(Vector((-t.y, t.x, 0)))           # to the walker's left: the outer (south) side is +
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        na, nb = dirs[i], dirs[i + 1]
        wa, wb = RW + 0.4, RW + 0.4
        for bed in range(3):
            cuts = [0.0, rr.uniform(0.32, 0.68), 1.0]
            for u0, u1 in zip(cuts, cuts[1:]):
                q = []
                push = rr.uniform(-0.1, 1.1) if bed else rr.uniform(0.0, 0.5)
                for u in (u0, u1):
                    p = a.lerp(b, u)
                    nn = na.lerp(nb, u).normalized()
                    zt = p.z * (1 - bed / 3) + (0 if bed == 0 else rr.uniform(-0.3, 0.5))
                    zb = -1.5 if bed == 2 else p.z * (1 - (bed + 1) / 3) - 0.5
                    for sg in (-1, 1):
                        w = (wa * (1 + 0.15 * bed) + push * (sg > 0) * (1 + 0.4 * bed) + rr.uniform(-0.15, 0.25) * bed)
                        for ww, z in ((w, zt), (w + rr.uniform(0.4, 1.0), max(zb + 0.4, zt - rr.uniform(0.9, 2.0))), (w + rr.uniform(0.2, 0.9), zb)):
                            e = p + nn * sg * ww
                            q.append((e.x, e.y, z))
                hull(rr.choice(('skala', 'skala2', 'skala', 'skala3')) if bed else ('skala2' if i % 2 else 'skala'), q)
    T = bvh(['rampa', 'skala_wycia'])
    # the skin: rows across the way, one after another without a break, every point on the rock under it
    way = [pts[0] - (pts[1] - pts[0]).normalized() * 1.6] + pts[:-1] + [Vector((*LR.xy, LR.z)), LR + (LT - LR) * 0.16, LR + (LT - LR) * 0.40]
    C = []
    for i, (a, b) in enumerate(zip(way, way[1:])):
        m = max(1, round((b - a).length / 2.3))
        C += [(a.lerp(b, k / m), i + k / m) for k in range(m)]
    C.append((way[-1], len(way) - 1.0))
    V = (-1.0, -0.72, -0.46, -0.2, 0.06, 0.3, 0.52, 0.76, 1.0)
    rows, L = [], 0.0
    for i, (c, u) in enumerate(C):
        a, b = C[max(0, i - 1)][0], C[min(len(C) - 1, i + 1)][0]
        t = Vector(((b - a).x, (b - a).y, 0)).normalized()
        nn = Vector((-t.y, t.x, 0))
        L += (c - C[max(0, i - 1)][0]).length
        end = smooth((len(C) - 1 - i) / 5)                        # it runs out on the bare rock
        w = (RW - 0.35) * (0.35 + 0.65 * end) * (1 if i else 0.8)
        row = []
        for k, v in enumerate(V):
            rim = abs(v) == 1.0
            x = v * w * (rr.uniform(0.82, 1.06) if rim else 1) + (0 if rim else rr.uniform(-0.28, 0.28))
            p = c + nn * x + t * (rr.uniform(-0.5, 0.5) if 0 < i < len(C) - 1 else 0)
            z = top(T, p.x, p.y, c.z + 1.6)
            z = c.z if z is None or abs(z - c.z) > 1.3 else z
            sunk = i in (0, len(C) - 1)
            z = (max(z, gz(p.x, p.y)) if i < 2 else z) + (-0.22 if rim or sunk else 0.20)
            mid = 0.5 * math.sin(L * 0.23) + 0.25 * math.sin(L * 0.61 + 1)      # where the worn line wanders, how wide it is
            row.append((Vector((p.x, p.y, z)), abs(x - mid) - (1.75 + 0.45 * math.sin(L * 0.41 + 2)) * (0.3 + 0.7 * end)))
        rows.append(row)
    for i, (A, B) in enumerate(zip(rows, rows[1:])):
        for k in range(len(V) - 1):
            q = (A[k + 1], B[k + 1], B[k], A[k])
            for t in (((0, 1, 2), (0, 2, 3)) if (i + k) % 2 else ((0, 1, 3), (1, 2, 3))):
                e = sum(q[j][1] for j in t) / 3 + rr.uniform(-0.12, 0.12)
                m = ('ziemia2' if rr.random() < 0.18 else 'ziemia') if e < 0 else 'wygon2' if e < 0.55 else 'wygon' if e < 1.2 else 'trawa'
                p3 = [q[j][0] for j in t]
                if (p3[1] - p3[0]).cross(p3[2] - p3[0]).z < 0:
                    p3.reverse()
                poly(m, p3)
    # fins of rock standing against its outer side, all below the tread
    for (i, u, r, q) in ((1, 0.15, 3.0, 0.72), (1, 0.62, 3.4, 0.9), (2, 0.05, 3.2, 0.7), (2, 0.42, 2.6, 0.92), (3, 0.42, 3.2, 0.84), (0, 0.8, 2.6, 0.7), (3, 0.85, 3.2, 0.68), (4, 0.4, 3.0, 0.8)):
        c = pts[i].lerp(pts[i + 1], u)
        nn = dirs[i].lerp(dirs[i + 1], u).normalized()
        e = c + nn * (RW + 2.6)
        shard(e.x, e.y, r, r * 0.8, c.z * q, (-nn.x * 2.2, -nn.y * 2.2), 0.4, 172 + i * 7 + int(u * 10), 5.5, 1.1, cut_a=math.atan2(-nn.y, -nn.x))
    # a few edge stones on the outer side
    for (i, u, s) in ((0, 0.55, 0.9), (1, 0.35, 1.2), (1, 0.85, 0.8), (2, 0.5, 1.1), (3, 0.25, 0.8)):
        c = pts[i].lerp(pts[i + 1], u) + dirs[i].lerp(dirs[i + 1], u) * (RW + 0.1)
        rock('skala2', (c.x, c.y, c.z + s * 0.3), (s * 1.2, s, s), 180 + i * 10 + int(u * 10), 11, 0.5)


# ---------------------------------------------------------------- dens
def bed(x, y, r, seed, z=None):
    """A wolf's bed: grass pressed flat into a ring that lies on the ground, a hollow in the middle, blades swept round."""
    rr = random.Random(seed)
    n = 13

    def pt(q, h, i, j=0.0):
        a = -2 * math.pi * i / n
        k = r * q * (1 + rr.uniform(-j, j))
        px, py = x + k * math.cos(a), y + k * math.sin(a)
        return (px, py, (gz(px, py) if z is None else z) + h)
    A, B, C = [pt(1.12, -0.12, i, 0.07) for i in range(n)], [pt(0.80, 0.34, i, 0.05) for i in range(n)], [pt(0.45, 0.14, i) for i in range(n)]
    strip('sloma2', list(reversed(A)), list(reversed(B)))
    strip('sloma', list(reversed(B)), list(reversed(C)))
    poly('sloma2', list(reversed(C)))
    for k in range(int(19 * r / 2.5)):
        a = rr.uniform(0, 6.28)
        q = r * rr.uniform(0.62, 1.12)
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        p = Vector((px, py, (gz(px, py) if z is None else z) + 0.22))
        limb(rr.choice(['sloma', 'sloma2', 'wygon']), p, p + Vector((-math.sin(a), math.cos(a), 0)) * rr.uniform(0.8, 1.5) + Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, rr.uniform(-0.05, 0.4))), 0.12, 0.0, 3)


def fur(x, y, z, seed, s=1.0):
    """A tuft of shed fur: a few soft flat wisps."""
    rr = random.Random(seed)
    a0 = rr.uniform(0, 6.28)
    for k in range(3):
        a = a0 + k * 2.1 + rr.uniform(-0.4, 0.4)
        p = Vector((x, y, z + 0.08))
        limb(('siersc', 'siersc2')[(seed + k) % 2 if k else 0], p, p + Vector((math.cos(a) * 0.9 * s, math.sin(a) * 0.9 * s, 0.28 * s)), 0.3 * s, 0.04, 4)


def long_bone(c, L, a, seed, tilt=0.0):
    p, q = Vector(c), Vector(c) + Vector((math.cos(a) * L, math.sin(a) * L, tilt))
    m = 'kosc' if seed % 3 else 'kosc2'
    r = 0.13 + 0.03 * L
    limb(m, p, q, r, r * 0.85, 4)
    for e, s in ((p, 1), (q, -1)):
        blob(m, e, (r * 1.75, r * 1.75, r * 1.4), seed, 6)


def deer_skull(c, s, rz, seed, antlers=True, sweep=1.0):
    """An old stag's skull, bleached clean."""
    rr = random.Random(seed)
    with place(c, rz=rz):
        hull('kosc', [(x * s, y * s, z * s) for x, y, z in ((-0.5, 0.5, 0), (0.5, 0.5, 0), (-0.55, -0.3, 0), (0.55, -0.3, 0), (-0.4, 0.45, 0.85),
                                                          (0.4, 0.45, 0.85), (-0.45, -0.3, 0.75), (0.45, -0.3, 0.75))])
        hull('kosc2', [(x * s, y * s, z * s) for x, y, z in ((-0.42, -0.3, 0), (0.42, -0.3, 0), (-0.36, -0.3, 0.62), (0.36, -0.3, 0.62), (-0.2, -1.6, 0.02),
                                                           (0.2, -1.6, 0.02), (-0.16, -1.5, 0.32), (0.16, -1.5, 0.32))])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.47 * s, -0.12 * s, 0.48 * s), (0.18 * s, 0.32 * s, 0.28 * s), (0, 0, sx * 0.2))
            if antlers:
                p = [Vector((sx * x * s, y * sweep * s, z * s)) for x, y, z in ((0.28, 0.4, 0.8), (0.9, 0.9, 1.6), (1.5, 0.8, 2.6), (1.45, 0.3, 3.5))]
                for a, b, r in ((0, 1, 0.12), (1, 2, 0.1), (2, 3, 0.075)):
                    limb('kosc2', p[a], p[b], r * s, r * 0.75 * s, 4)
                limb('kosc2', p[1], p[1] + Vector((sx * 0.15, -0.8, 0.75)) * s, 0.08 * s, 0.0, 4)
                limb('kosc2', p[2], p[2] + Vector((sx * 0.65, 0.35, 0.7)) * s, 0.08 * s, 0.0, 4)


def stag_skull(c, s, rz):
    """The great stag's skull, nose down on the boulder, looking over the plaza: a broad brow, deep eye sockets between brow
    and cheekbone, a long tapered muzzle with its nostrils, antlers on thick burrs, five points a side."""
    def H(m, pts, both=False):
        for sx in ((-1, 1) if both else (1,)):
            hull(m, [(sx * x * s, y * s, z * s) for x, y, z in pts])

    def sym(P):
        return [(sx * x, y, z) for x, y, z in P for sx in (-1, 1)]
    with place(c, rz=rz, rx=0.86):
        H('kosc', sym([(0.34, 0.72, 0.10), (0.46, 0.55, 0.62), (0.30, 0.62, 0.92), (0.52, 0.10, 0.80), (0.36, 0.05, 1.02), (0.36, 0.05, 0.05), (0.30, -0.42, 0.72), (0.26, -0.45, 0.10)]))    # the braincase
        H('kosc', sym([(0.31, -0.25, 0.80), (0.33, -0.30, 0.22), (0.24, -1.05, 0.56), (0.28, -1.05, 0.16), (0.13, -1.85, 0.30), (0.19, -1.85, 0.06), (0.10, -2.05, 0.12)]))     # the muzzle
        H('kosc2', sym([(0.17, -1.72, 0.03), (0.20, -1.72, 0.14), (0.08, -2.22, 0.02), (0.08, -2.18, 0.12)]))    # its tip
        H('kosc2', sym([(0.27, -0.55, 0.14), (0.22, -1.40, 0.12), (0.25, -0.55, -0.10), (0.20, -1.40, -0.07)]))     # the teeth's row
        H('oczodol', [(0.03, -1.52, 0.42), (0.12, -1.55, 0.38), (0.03, -1.90, 0.31), (0.09, -1.88, 0.27), (0.05, -1.7, 0.2)], True)    # nostrils
        H('oczodol', [(0.24, -0.02, 0.90), (0.25, -0.44, 0.80), (0.28, -0.46, 0.36), (0.30, 0.04, 0.34), (0.50, -0.02, 0.84), (0.44, -0.40, 0.72), (0.46, -0.38, 0.38), (0.52, 0.0, 0.40)], True)    # eye sockets
        H('kosc', [(0.20, -0.06, 0.88), (0.22, 0.30, 0.90), (0.62, -0.06, 0.62), (0.63, -0.02, 0.88), (0.54, 0.30, 0.80), (0.44, -0.10, 1.00), (0.50, 0.12, 1.02), (0.22, -0.08, 1.04)], True)    # the brow over them
        H('kosc2', [(0.24, -0.86, 0.46), (0.30, -0.80, 0.16), (0.40, -0.52, 0.58), (0.52, -0.42, 0.50), (0.46, -0.32, 0.16), (0.63, 0.00, 0.52), (0.56, 0.04, 0.18), (0.42, 0.42, 0.44), (0.36, 0.42, 0.22)], True)    # the cheekbones
        for sx in (-1, 1):
            q = [Vector((sx * x * s, y * s, z * s)) for x, y, z in ((0.27, 0.36, 0.84), (0.42, 0.52, 1.22), (0.92, 1.12, 1.72), (1.42, 1.98, 2.42), (1.50, 2.78, 3.02), (1.22, 3.42, 3.62))]
            limb('kosc', q[0], q[1], 0.21 * s, 0.17 * s, 6)
            limb('kosc2', q[0].lerp(q[1], 0.45), q[0].lerp(q[1], 0.80), 0.29 * s, 0.25 * s, 7)        # the burr
            for a, b, r0, r1 in ((1, 2, 0.19, 0.155), (2, 3, 0.16, 0.13), (3, 4, 0.135, 0.10), (4, 5, 0.10, 0.02)):
                limb('kosc2', q[a], q[b], r0 * s, r1 * s, 5)
            for a, t, (x, y, z), L, r in ((1, 0.25, (0.35, -0.75, 0.55), 0.95, 0.12), (2, 0.15, (0.55, -0.45, 0.75), 0.80, 0.10), (3, 0.25, (0.75, 0.10, 0.75), 0.90, 0.10), (4, 0.10, (0.75, 0.80, 0.45), 0.75, 0.085)):
                p = q[a].lerp(q[a + 1], t)
                limb('kosc', p, p + Vector((sx * x, y, z)).normalized() * L * s, r * s, 0.0, 5)


def ribs(c, s, rz, n=5):
    """An old rib cage lying on its side in the grass."""
    with place(c, rz=rz):
        for k in range(n + 2):
            blob('kosc2', (0, (k - n / 2) * 0.75 * s, 0.35 * s), (0.28 * s, 0.33 * s, 0.26 * s), k, 6)
        for k in range(n):
            y = (k - n / 2 + 0.7) * 0.78 * s
            h = (1.7 - 0.13 * (k - 1.5) ** 2) * s
            pts = [Vector((0.1 * s, y, 0.4 * s)), Vector((0.75 * s, y - 0.1 * s, h)), Vector((1.75 * s, y - 0.25 * s, h * 0.95)), Vector((2.35 * s, y - 0.35 * s, h * 0.35))]
            for a, b, r in ((0, 1, 0.12), (1, 2, 0.11), (2, 3, 0.09)):
                limb('kosc', pts[a], pts[b], r * s, r * s * 0.8, 4)


def den(x, y, rz, w, h, seed):
    """A cave mouth in the tor's foot: leaning jambs, two broken brows meeting over it like a muzzle, a jutting crown of
    shards above, rock teeth hanging from the brows, the dark behind."""
    global G
    rr = random.Random(seed)
    z = gz(x, y - 1.0) - 0.05
    side = 1 if seed % 2 else -1
    hw = w / 2
    great = seed == 11
    G = 'nory'
    with place((x, y, z), rz=rz):
        for sg in (-1, 1):                      # the jambs lean over the opening
            t = 1.25 if sg == side else 0.95
            in0, in1 = sg * hw, sg * hw * 0.62
            ou0, ou1 = sg * (hw + 3.6 * t), sg * (hw * 0.62 + 2.6 * t)
            hh = h * (1.10 if sg == side else 0.94)
            hull('skala' if sg == side else 'skala2',
                 [(in0, -0.6, -1), (ou0, 0.4, -1), (in0, 9, -1), (ou0, 9, -1), (in1, -0.2, hh), (ou1, 0.8, hh * 0.93),
                  (in1, 9, hh), (ou1, 9, hh), (ou0 * 1.03, 1.6, hh * 0.45), ((in0 + ou0) / 2, -1.5, hh * 0.3)])
            # a broken shard leaning against its foot
            q, f = sg * (hw + 2.7 * t), rr.uniform(0.5, 0.68)
            hull('skala2' if sg == side else 'skala_c', [(q - 1.5, -2.3, -1), (q + 1.6, -2.0, -1), (q + 1.9, 1.5, -1), (q - 1.4, 1.5, -1), (q - 0.9 - sg * 0.5, -1.3, h * f * 0.8), (q + 0.7 - sg * 0.6, -0.9, h * f), (q - sg * 0.6, 1.4, h * f * 1.05)])
            # its brow: a slab rising from the jamb to the middle, the lip broken
            o, up = sg * (hw + 3.3), 1.0 if sg == side else 0.9
            e = -sg * hw * 0.16
            hull('skala3' if sg == side else 'skala', [(o, -1.3, h * 0.74), (o * 1.04, 8, h * 0.74), (o * 0.86, -2.3, h * 1.16 * up), (o * 0.95, 8, h * 1.25 * up), (sg * hw * 0.5, -2.7, h * 0.88 * up),
                                                          (e, -3.0, h * 0.99 * up), (e, 8, h * 0.99 * up), (e, -3.7, h * 1.26 * up), (e, 6, h * 1.5 * up), (sg * hw * 0.55, -3.5, h * 1.1 * up)])
        # the crown: shards rising out of the brows into the tor
        for (u, v, rx, ry, t, lx, m) in ((-0.62 * hw, 2.6, hw * 0.62, 2.8, 1.80, -0.8, 'skala2'), (0.60 * hw, 2.2, hw * 0.60, 2.6, 1.95, 0.9, 'skala'), (0.05 * hw, 3.6, hw * 0.55, 2.8, 2.35, 0.1, 'skala3')):
            k0 = rr.uniform(0, 1)
            P = [(u + rx * rr.uniform(0.85, 1.1) * math.cos(k0 + i * 1.047), v + ry * rr.uniform(0.85, 1.1) * math.sin(k0 + i * 1.047), h * 1.02) for i in range(6)]
            P += [(u + lx + (p[0] - u) * 0.42, v + 0.6 + (p[1] - v) * 0.42, h * (0.35 + 0.72 * t if great else 0.55 + 0.55 * t) * (1 - 0.10 * (i % 3))) for i, p in enumerate(P)]
            hull(m, P)
        # rock teeth under the brows (a player walks in under them)
        for k in range(7 if great else 5):
            u = (-0.62 + 1.24 * (k + rr.uniform(0.25, 0.75)) / (7 if great else 5)) * hw
            zt = h * (0.98 - 0.13 * abs(u) / hw) * (1.0 if u * side > 0 else 0.92) + 0.5
            L = h * rr.uniform(0.13, 0.2) + 0.7
            limb('skala_c' if k % 2 else 'skala2', (u, -2.2 + rr.uniform(-0.2, 0.3), zt), (u + rr.uniform(-0.15, 0.15), -2.3, zt - L), 0.42 + 0.03 * h, 0.0, 5)
        hull('mrok', [(sx * hw * q, yy, zz) for sx in (-1, 1) for yy in (4.6, 9) for q, zz in ((1.1, -0.5), (0.72, h * 1.05))])
        # amber eyes in the dark
        for ex, ez in (((-0.22 * w, h * 0.24), (0.12 * w, h * 0.31)) if great else ((0.05 * w, h * 0.38),)):
            for sg in (-1, 1):
                hull('oko', [(ex + sg * 0.34 + dx, 4.5 + dy, ez + dz) for dx, dy, dz in ((-0.17, 0, sg * 0.05), (0.17, 0, sg * 0.05), (0, 0, 0.12), (0, 0, -0.1), (0, 0.2, 0))])
    M = mtx((x, y, z), (0, 0, rz))
    T = bvh(['nory'])
    for u, v, r in ((-side * (hw + 0.6), 1.2, 1.5), (side * (hw * 0.75), 0.3, 1.3)) if great else ((side * (hw * 0.8), 0.6, 1.2),):
        p = M @ Vector((u, v, 0))
        drape('mech', T, p.x, p.y, r, seed + int(u * 10))
    # claw marks on the jambs, each den's its own: five long ones; three short ones the other way; two sets crossing
    R_ = M.to_3x3()
    for (u, zz, ax, dx, dz, n, w, m) in {11: ((hw + 0.9, 0.62, 0.55, 0.9, -4.6, 5, 0.17, 'skala_c'),),
                                         12: ((hw + 1.9, 0.62, -0.5, -1.3, -1.7, 3, 0.15, 'skala_c'),),
                                         13: ((hw + 1.0, 0.70, 0.42, 0.3, -2.6, 4, 0.12, 'skala_c'), (hw + 2.4, 0.42, -0.4, -1.4, -1.0, 2, 0.13, 'skala3'))}[seed]:
        rake(m, M @ Vector((side * u, -1.3, h * zz)), R_ @ Vector((side * ax, 0, 0.1)), R_ @ Vector((side * -dx, 0, dz)), R_ @ Vector((0, -1, 0.1)), n, w, T)
    G = 'legowiska'
    p = M @ Vector((-side * 0.8, 2.2, 0))
    bed(p.x, p.y, min(3.0, hw * 0.6), seed * 7)
    G = 'kosci'
    for k in range(6):
        q = M @ Vector((rr.uniform(-hw * 1.2, hw * 1.2), rr.uniform(-7.0, -3.4), 0))
        long_bone((q.x, q.y, gz(q.x, q.y) + 0.12), rr.uniform(0.7, 1.3), rr.uniform(0, 6.28), seed * 10 + k)
    G = 'legowiska'
    for k in range(4):
        q = M @ Vector((rr.uniform(-hw * 1.1, hw * 1.1), rr.uniform(-6.5, -1.5), 0))
        fur(q.x, q.y, gz(q.x, q.y), seed * 20 + k, rr.uniform(0.5, 0.8))


def rake(m, c, across, down, out, n, w, T=None):
    """Claw marks: `n` tapering cuts side by side from c, `across` apart, running `down`, a little proud of the face; with a
    tree they lie on the rock itself, bent where it bends."""
    c, across, down, out = Vector(c), Vector(across), Vector(down), Vector(out).normalized()
    s = down.cross(out).normalized() * w

    def on(p):
        h = T.ray_cast(p + out * 7, -out, 16)[0] if T else None
        return h if h else p
    for k in range(n):
        q = abs(k - (n - 1) / 2)
        a = c + across * k + down * (0.10 * q + 0.05 * (k % 2))
        b = a + down * (1.0 - 0.13 * q - 0.08 * ((k * 2) % 3))
        if not T:
            mid = a.lerp(b, 0.42)
            hull(m, [a - out * 0.1, b - out * 0.1, mid + s, mid - s, mid + out * 0.09, mid - out * 0.25])
            continue
        P = [on(a.lerp(b, t)) for t in (0, 0.3, 0.65, 1)]
        if max(abs((p - P[1]).dot(out)) for p in P) > 2.6:      # it would run off an edge
            continue
        E = [P[0] - out * 0.06] + [P[i] + s * q_ * sg + out * 0.05 for i, q_ in ((1, 1.0), (2, 0.75)) for sg in (-1, 1)] + [P[3] - out * 0.06]
        for t in ((0, 1, 2), (1, 3, 4), (1, 4, 2), (3, 5, 4)):
            p3 = [E[i] for i in t]
            if (p3[1] - p3[0]).cross(p3[2] - p3[0]).dot(out) < 0:
                p3.reverse()
            poly(m, p3)


def midden():
    """The pack's old bones before the great mouth, gnawed and bleached clean: a low heap, a rib cage, two skulls."""
    global G
    G = 'kosci'
    rr = random.Random(341)
    cx, cy = -5.2, 4.4
    for k in range(20):
        a, q = rr.uniform(0, 6.28), 2.5 * math.sqrt(rr.random())
        px, py = cx + q * math.cos(a) * 1.25, cy + q * math.sin(a) * 0.8
        long_bone((px, py, gz(px, py) + 0.12 + 0.62 * max(0, 1 - q / 2.2)), rr.uniform(0.9, 1.7), rr.uniform(0, 6.28), 360 + k, rr.uniform(-0.1, 0.25))
    deer_skull((cx - 0.4, cy - 0.7, gz(cx, cy) + 0.55), 0.8, 0.5, 1)
    deer_skull((cx + 2.7, cy - 1.3, gz(cx + 2.7, cy - 1.3)), 0.62, -0.5, 2, False)
    ribs((cx - 4.3, cy - 0.4, gz(cx - 4.3, cy - 0.4) - 0.1), 0.85, 0.9)


def dens():
    global G
    for d in DENS:
        den(*d)
    # day beds in the lee of the banks
    G = 'legowiska'
    for k, (x, y, r) in enumerate(((-26, -15, 2.4), (24, -27, 2.4), (22.5, -5.5, 2.1), (-22, -34, 2.2))):
        bed(x, y, r, 300 + k)
        fur(x + r * 0.9, y - r * 0.8, gz(x + r * 0.9, y - r * 0.8), 320 + k, 0.7)
    midden()
    G = 'kosci'
    deer_skull((28.5, 1.5, gz(28.5, 1.5)), 0.7, -0.7, 2, False)
    deer_skull((-33.5, 0.5, gz(-33.5, 0.5)), 0.75, 0.9, 3)
    ribs((26, -34.5, gz(26, -34.5) - 0.1), 0.8, -0.5, 4)
    deer_skull((29.0, -32.0, gz(29.0, -32.0)), 0.75, -0.9, 4)
    deer_skull((-9.2, -44.2, gz(-9.2, -44.2)), 0.75, 0.6, 5)
    rr = random.Random(340)
    for k, (x, y) in enumerate(((2, 5), (23, -32), (28, -35.5), (-31, -2), (-37, 0), (31, 0), (12, -4.5), (-19, -1), (-10, -42.5), (10.5, -44))):
        long_bone((x, y, gz(x, y) + 0.12), rr.uniform(0.8, 1.5), rr.uniform(0, 6.28), 350 + k)


# ---------------------------------------------------------------- spring and pool
def spring():
    global G
    G = 'zrodlo'
    x, y, rx, ry = POOL
    rr = random.Random(200)
    n = 14
    pl = [(x + rx * 0.97 * math.cos(2 * math.pi * i / n) * rr.uniform(0.95, 1.05), y + ry * 0.97 * math.sin(2 * math.pi * i / n) * rr.uniform(0.95, 1.05), 0.18) for i in range(n)]
    poly('woda', pl)
    patch_ = [(x + rx * 0.5 * math.cos(2 * math.pi * i / 8) - 0.5, y + 1.7 + ry * 0.34 * math.sin(2 * math.pi * i / 8), 0.24) for i in range(8)]
    poly('woda3', patch_)
    # stones round the pool, open towards the plaza where the wolves drink
    for i in range(17):
        a = 2 * math.pi * i / 17
        if -1.35 < (a if a < math.pi else a - 2 * math.pi) < -0.35:
            continue
        s = rr.uniform(0.6, 1.15)
        px, py = x + (rx + 0.6) * math.cos(a), y + (ry + 0.6) * math.sin(a)
        if stream_d(px, py) < 0.6:
            continue
        rock(('skala', 'skala2', 'skala3', 'mech')[rr.randrange(4)], (px, py, gz(px, py) + 0.2), (s * 1.15, s, s * 0.8), 210 + i, 10, 0.5)
    # the fall: found on the rock's face by rays, broken drops into its own basin at the rock's foot
    T = bvh(['skrzydla', 'glazy'])
    xs = STREAM[0][0]
    pts = []
    for z in (12.3, 11.0, 9.2, 7.3, 5.2, 3.1, 0.95):
        h = [T.ray_cast(Vector((xs + q, -4, z)), Vector((0, 1, 0)))[0] for q in (-0.8, 0, 0.8)]
        pts.append(Vector((xs, min([p.y for p in h if p] or [17]) - 0.22, z)))
    for i in range(1, len(pts)):
        pts[i].y = min(pts[i].y, pts[i - 1].y - 0.05)
    pts.insert(0, Vector((xs, pts[0].y + 2.0, 12.55)))
    ws = [0.55, 0.75, 1.05, 0.9, 1.25, 1.15, 1.6, 2.1]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        w0, w1 = ws[i], ws[i + 1]
        o = Vector((0, -0.10, 0.05))
        poly('woda3', [a + Vector((-w0, 0, 0)), b + Vector((-w1, 0, 0)), b + Vector((w1, 0, 0)), a + Vector((w0, 0, 0))])
        for q0, q1, hw_ in ((-0.55, -0.5, 0.16), (-0.05, 0.05, 0.1), (0.5, 0.55, 0.13)):
            if (i + int(q0 * 4)) % 3 == 2:
                continue
            poly('woda2', [a + o + Vector((w0 * q0 - hw_, 0, 0)), b + o + Vector((w1 * q1 - hw_ * 1.3, 0, 0)), b + o + Vector((w1 * q1 + hw_ * 1.3, 0, 0)), a + o + Vector((w0 * q0 + hw_, 0, 0))])
        if 0 < i:                           # broken rock lips carry the water off the face
            sg = -1 if i % 2 else 1
            rock('skala2' if i % 2 else 'skala3', (xs + sg * (w0 + 0.85), (a.y + b.y) / 2 + 0.2, (a.z + b.z) / 2), (1.1, 1.0, 1.5), 240 + i, 10)
    # its source: a cleft under the green top, dark inside, a lintel wedged over it, wet stone for a sill
    e = pts[1]
    fr = lambda a, b, c: Vector((e.x + a, e.y + b, e.z + c))  # noqa: E731
    poly('mrok', [fr(a, 0.14, c) for a, c in ((-1.7, -0.7), (1.7, -0.7), (1.5, 1.8), (0.4, 2.5), (-1.4, 2.1))])
    for sg, m, h in ((-1, 'skala3', 2.2), (1, 'skala2', 2.5)):
        hull(m, [fr(sg * a, b, c) for a, b, c in ((0.95, -0.95, -1.5), (2.8, -0.5, -1.6), (0.95, 2.4, -1.5), (2.9, 2.6, -1.5), (1.05, -0.85, h * 0.5), (2.5, -0.45, h * 0.55), (0.85, -0.65, h), (2.1, -0.3, h * 1.05), (0.8, 2.6, h), (2.1, 2.8, h))])
    hull('skala', [fr(a, b, c) for a, b, c in ((-2.6, -1.1, 2.05), (0.2, -1.7, 1.85), (2.5, -1.2, 2.25), (-2.7, 3.0, 2.0), (2.7, 3.0, 2.2), (-2.1, -0.7, 3.0), (0.3, -1.15, 3.1), (2.1, -0.7, 3.3), (-2.2, 3.2, 3.2), (2.2, 3.2, 3.4))])
    hull('mech', [fr(a, b, c) for a, b, c in ((-1.9, -0.7, 3.0), (0.3, -1.32, 2.95), (1.9, -0.7, 3.2), (-0.6, -1.5, 2.4), (-2.3, 3.4, 3.2), (2.3, 3.4, 3.4), (-1.2, 1.0, 3.5), (1.2, 1.0, 3.7))])
    hull('skala2', [fr(a, b, c) for a, b, c in ((-1.3, 0.05, -0.12), (1.3, 0.05, -0.12), (-1.2, 1.9, 0.08), (1.2, 1.9, 0.08), (-1.2, 0.2, -1.3), (1.2, 0.2, -1.3), (-1.2, 1.9, -1.3), (1.2, 1.9, -1.3))])
    foot = pts[-1]
    for k in range(6):
        blob('woda2', (xs + (k - 2.5) * 0.68, foot.y - 0.3 - 0.3 * (k % 2), foot.z), (0.5, 0.42, 0.26), 260 + k, 7)
    # its basin and the stream to the pool: one sheet, a little fall over stones before the pool
    bx, by, br = STREAM[0]
    yb = max(foot.y + 0.1, by + 1.0)
    C = [(STREAM[0], 0.0)] + [((x_ + (x2 - x_) * t, y_ + (y2 - y_) * t, w_ + (w2 - w_) * t), 0) for (x_, y_, w_), (x2, y2, w2) in zip(STREAM, STREAM[1:]) for t in (0.34, 0.67, 1.0)]
    br += 0.2
    A = [Vector((bx - br, yb, level(20))), Vector((bx + br, yb, level(20)))]
    for (cx, cy, w), _ in C:
        w += 0.22
        B = [Vector((cx - w, cy - 0.1, level(cy))), Vector((cx + w, cy + 0.3, level(cy + 0.3)))]
        poly('woda', [A[0], B[0], B[1], A[1]])
        if abs(A[0].z - B[0].z) > 0.12:
            for q in (0.25, 0.55, 0.8):
                p0, p1 = A[0].lerp(A[1], q), B[0].lerp(B[1], q + 0.04)
                u = Vector((0.17, 0, 0))
                poly('woda2', [p0 - u + Vector((0, 0, 0.06)), p1 - u + Vector((0, 0, 0.06)), p1 + u + Vector((0, 0, 0.06)), p0 + u + Vector((0, 0, 0.06))])
        A = B
    for k, ((cx, cy, w), _) in enumerate(C):    # stones along both banks, two in the water
        for sg in (-1, 1):
            r = rr.uniform(0.5, 0.95)
            px, py = cx + sg * (w + 0.35 + rr.uniform(0, 0.4)), cy + rr.uniform(-0.4, 0.4)
            rock(('skala', 'skala2', 'skala3')[rr.randrange(3)], (px, py, level(py) + 0.15), (r * 1.1, r, r * 0.8), 270 + 2 * k + (sg > 0), 9)
    rock('skala2', (-26.1, 10.6, level(10.6) - 0.05), (0.65, 0.5, 0.45), 296, 10)
    rock('skala3', (-27.4, 9.9, level(9.9) - 0.05), (0.5, 0.45, 0.4), 297, 10)
    for k in range(24):
        a = rr.uniform(1.9, 4.2)
        px, py = x + (rx + rr.uniform(-0.7, 1.3)) * math.cos(a), y + (ry + rr.uniform(-0.7, 1.3)) * math.sin(a)
        if stream_d(px, py) < 0.5:
            continue
        z = max(gz(px, py), -0.2)
        limb('trzcina', (px, py, z - 0.2), (px + rr.uniform(-0.5, 0.5), py + rr.uniform(-0.5, 0.5), z + rr.uniform(2.0, 3.6)), 0.14, 0.0, 3)


# ---------------------------------------------------------------- trees
def scratches(p, r, z, a, seed):
    """Claw marks: three sets of four pale raking cuts round the trunk's side at angle a."""
    rr = random.Random(seed)
    for q in range(3):
        aa, z0 = a + (q - 1) * 0.95, z + (0.0, 1.5, 0.6)[q]
        for k in range(4):
            b = aa + (k - 1.5) * 0.27 / max(0.6, r)
            L = 2.5 - 0.25 * abs(k - 1.5)
            t0, t1 = p(z0 + L + rr.uniform(-0.1, 0.1)), p(z0)
            u0, u1 = Vector((math.cos(b), math.sin(b), 0)), Vector((math.cos(b + 0.2), math.sin(b + 0.2), 0))
            rake('drewno_j', t0 + u0 * r * 0.93, (0, 0, 0), t1 + u1 * r * 0.98 - t0 - u0 * r * 0.93, u0, 1, 0.14)


def oak(x, y, h, lean, seed, face, crown=True):
    rr = random.Random(seed)
    z = gz(x, y)
    r = 1.15
    b0 = Vector((x, y, z - 0.6))
    b1 = Vector((x + lean[0], y + lean[1], z + h * 0.62))
    hull('kora', [(x + 1.9 * math.cos(i * 1.05 + seed), y + 1.9 * math.sin(i * 1.05 + seed), z - 0.4) for i in range(6)] +
         [(x + 1.1 * math.cos(i * 1.05), y + 1.1 * math.sin(i * 1.05), z + 1.5) for i in range(6)])
    limb('kora', b0, b1, r, 0.8, 7)
    scratches(lambda zz: b0.lerp(b1, (zz + 0.6) / (h * 0.62 + 0.6)) * 1.0, r, 2.6, face, seed)
    if not crown:
        for k in range(5):       # the splintered break
            a = k * 1.26
            limb('drewno_j' if k % 2 else 'kora2', b1 + Vector((0.45 * math.cos(a), 0.45 * math.sin(a), -0.4)), b1 + Vector((0.5 * math.cos(a), 0.5 * math.sin(a), rr.uniform(0.8, 2.2))), 0.32, 0.0, 4)
        limb('kora2', b0.lerp(b1, 0.72), b0.lerp(b1, 0.72) + Vector((-1.6, 1.2, 2.4)), 0.35, 0.08, 5)
        return
    for k in range(4):
        a = face + k * 1.57 + rr.uniform(-0.3, 0.3)
        e = b1 + Vector((math.cos(a) * h * 0.22, math.sin(a) * h * 0.22, h * rr.uniform(0.16, 0.3)))
        limb('kora', b1 - Vector((0, 0, 0.6)), e, 0.42, 0.18, 5)
        s = h * rr.uniform(0.18, 0.23)
        blob(('lisc', 'lisc2')[k % 2], e + Vector((0, 0, s * 0.3)), (s, s * 0.95, s * 0.78), seed * 5 + k, 13)
    blob('lisc2', b1 + Vector((0, 0, h * 0.36)), (h * 0.22, h * 0.22, h * 0.17), seed * 5 + 9, 13)


def lone_tree():
    """The howling tree on the crest: an old pine bent by the wind, its few boughs all streaming to the lee side."""
    global G
    G = 'drzewo_wycia'
    T = bvh(['turnia'])
    x0, y0 = 2.6, 37.6
    z = top(T, x0, y0) - 0.5
    P = [Vector((x0, y0, z)), Vector((x0 - 0.9, y0 - 0.2, z + 4.0)), Vector((x0 - 0.4, y0 - 0.5, z + 7.6)), Vector((x0 + 1.9, y0 - 0.7, z + 10.8)), Vector((x0 + 5.4, y0 - 0.8, z + 13.4)), Vector((x0 + 9.4, y0 - 0.9, z + 14.8))]
    R_ = [1.25, 1.0, 0.85, 0.66, 0.44, 0.12]
    for i in range(5):
        limb('kora' if i % 2 else 'kora2', P[i], P[i + 1], R_[i], R_[i + 1] * 1.02, 7)
        if 0 < i < 5:
            blob('kora', P[i], (R_[i] * 1.03, R_[i] * 1.03, R_[i] * 0.8), i, 9)
    for k in range(5):      # roots gripping the rock
        a = k * 1.26 + 0.3
        e = Vector((x0 + 3.0 * math.cos(a), y0 + 2.8 * math.sin(a), 0))
        e.z = (top(T, e.x, e.y) or z) - 0.2
        limb('kora', (x0 + 0.5 * math.cos(a), y0 + 0.5 * math.sin(a), z + 1.6), e, 0.5, 0.14, 5)
    # boughs: start on the trunk, run upwards and to the lee, flat streaming needles on them
    rr = random.Random(402)
    for k, (i, u, dx, dy, dz, s) in enumerate(((1, 0.7, 5.0, 2.2, 1.0, 0.8), (2, 0.1, 6.0, -2.4, 0.9, 0.95), (2, 0.9, 5.2, 2.8, 0.5, 0.95), (3, 0.4, 4.6, -3.0, 2.8, 1.0), (3, 0.9, 4.0, 2.4, 3.4, 0.9), (4, 0.3, 6.4, -1.4, -0.4, 1.0), (4, 0.85, 4.4, -0.2, 1.6, 1.1))):
        a = P[i].lerp(P[i + 1], u)
        e = a + Vector((dx, dy, dz))
        m = a.lerp(e, 0.5) + Vector((0, 0, 0.8))
        limb('kora', a, m, 0.32, 0.22, 5)
        limb('kora', m, e, 0.22, 0.08, 5)
        for j, (t, dd) in enumerate(((0.62, 0.7), (1.0, 0.45))):
            c = m.lerp(e, t) + Vector((0.6, rr.uniform(-0.4, 0.4), dd))
            blob('igly' if (k + j) % 2 else 'igly2', c, (2.9 * s * rr.uniform(0.9, 1.1), 1.7 * s, 0.75 * s), 410 + k * 3 + j, 12, (rr.uniform(-0.15, 0.15), -0.16, rr.uniform(-0.25, 0.25)))
    # two dead stubs on the windward side
    limb('martwe', P[1].lerp(P[2], 0.4), P[1].lerp(P[2], 0.4) + Vector((-1.9, -0.5, 1.5)), 0.26, 0.05, 5)
    limb('martwe', P[2].lerp(P[3], 0.3), P[2].lerp(P[3], 0.3) + Vector((-1.4, 0.5, 1.9)), 0.22, 0.04, 5)


def spruce(x, y, h, seed, face, claws=True):
    """An old spruce of the wolves' hills: a bare lower trunk raked by claws, ragged drooping tiers, some boughs broken off."""
    rr = random.Random(seed)
    z = gz(x, y)
    b0, b1 = Vector((x, y, z - 0.8)), Vector((x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), z + h))
    for k in range(5):
        a = k * 1.257 + seed
        limb('kora2', (x + 0.4 * math.cos(a), y + 0.4 * math.sin(a), z + 1.3), (x + 2.2 * math.cos(a), y + 2.2 * math.sin(a), gz(x, y) - 0.4), 0.5, 0.12, 4)
    limb('kora', b0, b0.lerp(b1, 0.45), 1.12, 0.72, 7)
    limb('kora', b0.lerp(b1, 0.44), b1, 0.72, 0.08, 5)
    if claws:
        scratches(lambda zz: b0.lerp(b1, (zz + 0.8) / (h + 0.8)), 1.0, 1.9, face, seed)
    for k in range(3):                      # dead stubs under the crown
        a, t = face + 1.6 + k * 1.5, 0.22 + 0.04 * k
        p = b0.lerp(b1, t)
        limb('martwe', p, p + Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, 0.5)), 0.2, 0.0, 4)
    T = 5
    for k in range(T):
        t = 0.37 + 0.63 * k / T
        c, top_ = b0.lerp(b1, t), b0.lerp(b1, min(1.0, t + 0.30))
        r = h * (0.235 - 0.036 * k) * rr.uniform(0.92, 1.08)
        n = 7
        a0 = rr.uniform(0, 6.28)
        R = []
        for i in range(2 * n):
            q = r * (rr.uniform(0.88, 1.15) if i % 2 == 0 else rr.uniform(0.52, 0.64))
            a = a0 + math.pi * i / n
            R.append(Vector((c.x + q * math.cos(a), c.y + q * math.sin(a), c.z - (0.30 * q if i % 2 == 0 else 0.10 * q))))
        for i in range(2 * n):
            j = (i + 1) % (2 * n)
            poly('igly' if i % 2 else 'igly2', [R[i], R[j], top_])
            if i % 2 == 0:
                poly('igly', [R[(i - 1) % (2 * n)] * 1.0, c + Vector((0, 0, 0.6)), R[j], R[i]])


def trees():
    global G
    G = 'drzewa'
    spruce(-55.5, -9, 27, 21, 0.1)
    spruce(56.5, -16, 23, 22, 3.0)
    oak(-38, -38.5, 12.5, (0.9, 0.2), 23, 0.6, False)
    spruce(29.0, -44.0, 21, 24, 2.6)
    spruce(60.5, -3, 28, 25, 3.3)
    spruce(-60.5, 12, 22, 26, 0.0, False)
    spruce(-22.5, -53.5, 25, 27, 0.9)
    spruce(23.0, -52.5, 22, 28, 2.4)
    # a fallen trunk on the east bank, raked by claws
    a, b = Vector((31.5, -22.5, gz(31.5, -22.5) + 0.75)), Vector((41.5, -25.5, 0))
    b.z = gz(b.x, b.y) + 0.6
    limb('martwe', a, b, 1.15, 0.85, 7)
    d = (b - a).normalized()
    for q in range(2):
        c = a.lerp(b, 0.26 + q * 0.34)
        rake('kora', c + Vector((0, -0.55, 0.86 - 0.1 * q)), d * 0.42, Vector((0.35, -0.62, -0.75)), (0, -0.75, 0.66), 4, 0.13)
    for k in range(5):
        an = k * 1.26
        limb('kora', a - d * 0.1, a - d * 1.4 + Vector((0, 1.5 * math.cos(an), 1.4 * math.sin(an))), 0.4, 0.05, 4)
    limb('martwe', a.lerp(b, 0.75), a.lerp(b, 0.75) + Vector((1.4, 0.6, 2.4)), 0.35, 0.06, 5)
    # bushes against the rocks
    for k, (x, y, s) in enumerate(((-58, 4, 1.3), (56, 19, 1.4), (-47, -11, 1.1), (52, -25, 1.2), (-38, -45, 1.3), (40, -44, 1.2), (-9.0, 57, 1.4), (47, 38, 1.5), (-52, 32, 1.5))):
        for j in range(3):
            rr = random.Random(k * 9 + j)
            px, py = x + rr.uniform(-1.2, 1.2) * s, y + rr.uniform(-1.2, 1.2) * s
            blob(('lisc', 'lisc2', 'mech')[(k + j) % 3], (px, py, gz(px, py) + 0.4 * s), (1.2 * s, 1.1 * s, 0.85 * s * (1 - 0.2 * j)), 700 + k * 3 + j, 11)


# ---------------------------------------------------------------- grass and flowers
def tuft(c, s, rr, ms=('trawa', 'trawa3', 'trawa2')):
    x, y, z = c
    for j in range(rr.randint(3, 5)):
        a = rr.uniform(0, 6.28)
        h = s * rr.uniform(1.0, 1.8)
        lx, ly = math.cos(a) * 0.38 * s, math.sin(a) * 0.38 * s
        limb(rr.choice(ms), (x + lx * 0.4, y + ly * 0.4, z - 0.15), (x + lx * 1.7, y + ly * 1.7, z + h), 0.17 * s, 0.0, 3)


def flower(c, col, rr):
    x, y, z = c
    limb('trawa2', (x, y, z - 0.1), (x + rr.uniform(-0.3, 0.3), y + rr.uniform(-0.3, 0.3), z + 1.0), 0.28, 0.0, 3)
    for j in range(rr.randint(4, 6)):
        fx, fy = x + rr.uniform(-1.0, 1.0), y + rr.uniform(-1.0, 1.0)
        h, s = rr.uniform(0.5, 1.1), rr.uniform(0.11, 0.17)
        hull(col, [(fx - s, fy - s * 0.6, z + h), (fx + s, fy - s * 0.6, z + h), (fx, fy + s, z + h), (fx, fy, z + h - 0.4)])


def greenery():
    global G
    rr = random.Random(71)
    T = bvh(skip=('murawa',))

    def free(x, y, pad):
        if edge(x, y) > 0.95 or math.hypot(x - PX, y - PY) < PR + 0.4 or in_pool(x, y, 1.2):
            return False
        if trod(x, y) < pad or math.hypot(x - LOOK[0], y - LOOK[1]) < 7.5 or math.hypot(x - ELITE[0], y - ELITE[1]) < 9 or stream_d(x, y) < 1.3 or (abs(x) < 6 and y < PY):
            return False
        for d in DENS:
            if math.hypot(x - d[0], y - d[1]) < 6.5:
                return False
        t = top(T, x, y)
        return t is None or t < gz(x, y) + 0.05
    for (g, want, pad) in (('trawy', 235, 2.0), ('trawy2', 215, 2.0), ('kwiaty', 60, 2.4)):
        G = g
        n = tries = 0
        while n < want and tries < 9000:
            tries += 1
            x, y = rr.uniform(-RX, RX), rr.uniform(-RY, RY)
            if not free(x, y, pad):
                continue
            if g != 'kwiaty':
                # tall grass thickest on the banks
                if rr.random() > 0.35 + 0.13 * gz(x, y):
                    continue
                tuft((x, y, gz(x, y)), rr.uniform(0.9, 1.7) if g == 'trawy' else rr.uniform(1.3, 2.1), rr, ('trawa', 'trawa3', 'trawa2', 'wygon'))
            else:
                # drifts of one colour
                k = math.sin(x * 0.13 + 2) + math.sin(y * 0.15 - x * 0.05)
                if rr.random() > 0.35 + 0.3 * abs(k):
                    continue
                col = 'kwiat_b' if k > 0.2 else 'kwiat_f'
                flower((x, y, gz(x, y)), col, rr)
            n += 1
        print(g, n, tries)
    # grass on the crest, on caps and ledges
    G = 'kwiaty'
    T2 = bvh(['turnia', 'skrzydla', 'glazy'])
    for k in range(60):
        x, y = rr.uniform(-40, 40), rr.uniform(20, 55)
        h = T2.ray_cast(Vector((x, y, 90)), Vector((0, 0, -1)))
        if h[0] and h[1].z > 0.93 and dseg(x, y, [p[:2] for p in RAMP]) > RW + 1:
            tuft((x, y, h[0].z), rr.uniform(0.6, 1.1), rr)


# ---------------------------------------------------------------- walk checks (printed, not exported)
def checks():
    T = bvh()
    bad = 0
    for i in range(-16, 17):
        for j in range(-16, 17):
            if math.hypot(i, j) <= 16:
                z = top(T, PX + i, PY + j)
                bad += z > PLZ + 1.3
    # single-sided surfaces must face up or towards the bowl (the game culls back faces)
    for g, ms in (('murawa', None), ('rampa', ('trawa', 'ziemia', 'ziemia2', 'wygon', 'wygon2')), ('zrodlo', ('woda', 'woda3', 'woda2')), ('nory', ('ziemia2',)), ('legowiska', ('sloma', 'sloma2'))):
        for m, b in BM[g].items():
            if ms is None or m in ms:
                b.normal_update()
                # solids (closed hulls) have no boundary edges, sheets do
                n = sum(1 for f in b.faces if any(len(e.link_faces) == 1 for e in f.edges) and f.normal.z < -0.05)
                if n:
                    print('  FACES DOWN', g, m, n, 'of', len(b.faces))
    print('PLAZA r16 blocked samples:', bad)
    b2 = [(x, y, round(top(T, x, y), 1)) for y in range(-57, -35) for x in range(-6, 7) if top(T, x, y) > land(x, y) + 0.9]
    print('GATE WAY |x|<=6 blocked:', b2)
    line = [Vector(p[:2]) for p in RAMP] + [Vector(LR.xy), Vector(LT.xy)]
    worst = 0
    zs = []
    for a, b in zip(line, line[1:]):
        n = int((b - a).length)
        t = (b - a).normalized()
        nn = Vector((-t.y, t.x))
        for k in range(n):
            p = a.lerp(b, k / n)
            row = [top(T, p.x + nn.x * v, p.y + nn.y * v, 34 if b == line[-1] else 90) for v in (-1.8, 0, 1.8)]
            zs.append(row[1])
            if max(row) - min(row) > 1.6:
                print('  ramp side step', [round(c, 1) for c in p], [round(r, 1) for r in row])
    steps = [b - a for a, b in zip(zs, zs[1:])]
    print('RAMP', round(zs[0], 1), '->', round(zs[-1], 1), 'max step per stud', round(max(steps), 2), round(min(steps), 2))


def build_scene():
    ground()
    lookout()
    tor()
    howling_rock()
    ramp()
    spring()
    dens()
    lone_tree()
    trees()
    greenery()
    checks()


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(PAL[name])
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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('wilcze_legowisko')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-24s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(OUT, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))


main()
