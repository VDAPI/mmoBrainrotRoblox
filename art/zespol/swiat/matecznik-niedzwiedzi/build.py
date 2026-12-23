"""Niedźwiedzi Jar v01 (swiat.matecznik-niedzwiedzi): the Bears' Ravine of Szepczące Łąki (meadows_bearridge, lvl
16-20), the home of the brown bears, the last and most imposing Meadows hunting ground.

A horseshoe ravine: grey cliffs 45-60 studs high bend round a green floor, open to the front (-Y). Back left a 41-stud
waterfall leaps from a notch in the crown, breaks on a ledge and drops into a pool; a shallow stream (0.8 deep, players
wade it) runs out along the left cliff. Back middle the bears' lair: a cave 13 deep under a massive overhanging rock,
a bed of leaves and branches inside. Back right the mossy mouth of the real Moss Cave (Data/Areas/meadows caves
`meadows_cave`: 20 x 19.5 clear, dark lining, a black veil to leave out in the game). Right a dead hollow oak with
smashed wild hives, honey running down in amber. Clawed trunks, bilberry bushes, a fallen giant spruce as a natural
bridge over the stream, mossy boulders, spruces and old oaks on the rim, clean fish bones by the pool. The middle of
the floor stays empty and flat (plaza r 14 round (4, -12)), the way (5, -44) -> (4, -66) open.

Units: 1 Blender unit = 1 stud. Origin = the middle of the floor at ground level; +Y the back of the horseshoe, the
approach from -Y. Blender Z up, the GLB is Y up (game x, z, -y). One object per element group (jar_<group>), each with
its own material slots, object origin = bottom centre; the 1-stud marker `world_bear_ravine_01__ref` at the origin.
The stream bed (-1.4) and the pool (-2.8) lie under 0 (WPISY.md: terrain).

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234] [--res 50] [--out dir] [--dbg cams]

Renders (Cycles, 1 thread): _1 3/4 from above (south-west), _2 from the south-east, _3 the lair and the pool,
_4 player eye on the approach road. Montage: python3 montage.py v01 "<tris>"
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
REF = 'world_bear_ravine_01'
PREFIX = 'jar_'

PAL = {
    # ravine rock (style C), wet rock by the fall, the dark of the caves
    'skala': '#6B7075', 'skala2': '#5C6168', 'skala3': '#7C8083', 'skala_c': '#4E545B', 'skala_m': '#343B40',
    'ciemny': '#23262A', 'mrok': '#050608', 'zwir': '#8B867B', 'zwir2': '#77736A', 'piasek': '#A79E86',
    # ground
    'trawa': '#557A45', 'trawa2': '#4A6D3D', 'trawa3': '#648A4C', 'ziemia': '#6B5B46', 'ziemia2': '#5F5242',
    'dno': '#5E6358', 'mech': '#4F7440', 'mech2': '#5F8449', 'mech3': '#3F6136',
    # water
    'woda': '#1F6A74', 'woda_p': '#3F8F9A', 'woda_j': '#8CC4D2', 'piana': '#E4F1F5',
    # trees
    'kora': '#4A3A2E', 'kora2': '#3B2E26', 'kora_s': '#7A6C5C', 'drewno_j': '#CDB594', 'prochno': '#241A14',
    'igly': '#24442F', 'igly2': '#2F5438', 'igly3': '#1F3A29', 'lisc': '#4F7A3A', 'lisc2': '#5F8A40',
    'lisc3': '#426832',
    # lair bed, berries, flowers
    'liscie': '#8C7446', 'liscie2': '#6F5A3A', 'liscie3': '#A89052', 'jagoda': '#3E4A9A', 'jagoda2': '#5B4A8E',
    'kwiat_b': '#F2EFE6', 'kwiat_z': '#EAC94A',
    # hives and honey (amber, never red)
    'ul': '#B79A66', 'ul2': '#96794C', 'plaster': '#E3B64C', 'plaster2': '#96702A', 'miod': '#F0AE24',
    'miod2': '#FFD25E',
    # clean old bones
    'kosc': '#E6DFCE', 'kosc2': '#CEC5B0', 'oczodol': '#2A2420', 'huba': '#C98B4A',
}
EMIT = {'miod': 0.22, 'miod2': 0.3, 'piana': 0.12, 'woda_j': 0.06}
ROUGH = {'woda': 0.08, 'woda_p': 0.1, 'woda_j': 0.2, 'piana': 0.5, 'skala_m': 0.4, 'miod': 0.12, 'miod2': 0.12}
METAL = {}
CTX = {'c_grass': '#527643', 'c_grass2': '#567A45', 'c_cliff': '#5C6168', 'c_road': '#6B5B46', 'c_pine': '#24442F',
       'c_pine2': '#2F5438', 'c_far': '#46546F', 'c_far2': '#3B4860', 'c_snow': '#DCE5F0', 'c_man': '#3C4560',
       'c_trunk': '#3A2C22', 'c_bear': '#5A3B25', 'c_bear2': '#6E4A2E', 'c_woda': '#1F6A74', 'c_nos': '#1A1512'}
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
# the foot of the cliffs from the left arm's end round the back to the right arm's end: x, y, crown height
FOOT = [(-45, -61, 20), (-50, -46, 32), (-53, -28, 43), (-53, -8, 47), (-51, 10, 54), (-46, 25, 57), (-37, 36, 58),
        (-25, 42, 60), (-13, 45, 62), (2, 46, 60), (14, 44, 56), (24, 37, 52), (33, 28, 52), (41, 16, 50),
        (45, 2, 44), (45, -13, 36), (42, -26, 27), (37, -37, 16)]
FALL = (-35.0, 37.5, math.radians(43))      # the waterfall: local +Y into the rock
LAIR = (-1.0, 45.0, 0.0)
CAVE = (30.0, 29.0, math.radians(-45))      # the Moss Cave's mouth (map (745, 330) rot 45)
POOL = (-23.0, 19.5, 14.5, 14.0)
STREAM = [(-29, 10), (-32.5, -4), (-33.5, -18), (-34.5, -34), (-36.5, -50), (-37, -66)]
SW = 4.6                                    # the stream's half width
PLAZA = (4.0, -12.0, 14.0)
LIP = 41.0


def spline(P, n):
    """Points on a Catmull-Rom spline, n per span."""
    out = []
    P = [Vector(p) for p in P]
    Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    for i in range(1, len(Q) - 2):
        for k in range(n):
            t = k / n
            a, b_, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
            out.append(0.5 * ((2 * b_) + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    return out


EDGE = spline(FOOT, 12)
ELEN = [0.0]
for _i in range(1, len(EDGE)):
    ELEN.append(ELEN[-1] + (EDGE[_i].xy - EDGE[_i - 1].xy).length)
TOTAL = ELEN[-1]


def at(s):
    """Point, inward normal and crown height at arc length s."""
    s = max(0.0, min(TOTAL, s))
    i = 1
    while i < len(ELEN) - 1 and ELEN[i] < s:
        i += 1
    t = (s - ELEN[i - 1]) / max(1e-6, ELEN[i] - ELEN[i - 1])
    p = EDGE[i - 1].lerp(EDGE[i], t)
    d = (EDGE[min(i + 1, len(EDGE) - 1)] - EDGE[max(i - 2, 0)]).xy.normalized()
    return p.xy, Vector((d.y, -d.x)), p.z          # walking left end -> back -> right end the floor is on the right


def nearest(x, y):
    """Arc length of the foot's nearest point and the signed distance (+ = on the floor)."""
    best = (1e9, 0.0, 0.0)
    q = Vector((x, y))
    for i in range(0, len(EDGE)):
        d = (EDGE[i].xy - q).length
        if d < best[0]:
            p, n, _ = at(ELEN[i])
            best = (d, ELEN[i], (q - p).dot(n))
    return best[1], best[2]


S_FALL = nearest(FALL[0], FALL[1])[0]
S_LAIR = nearest(LAIR[0], LAIR[1])[0]
S_CAVE = nearest(CAVE[0], CAVE[1])[0]


def stream_d(x, y):
    """Distance from the stream's middle line."""
    q = Vector((x, y))
    best = 1e9
    for i in range(len(STREAM) - 1):
        a, b_ = Vector(STREAM[i]), Vector(STREAM[i + 1])
        t = max(0, min(1, (q - a).dot(b_ - a) / (b_ - a).length_squared))
        best = min(best, (a + (b_ - a) * t - q).length)
    return best


def pool_e(x, y):
    a = math.atan2(y - POOL[1], x - POOL[0])
    k = 1 + 0.06 * math.sin(3 * a + 1) + 0.04 * math.cos(5 * a)
    return math.hypot((x - POOL[0]) / (POOL[2] * k), (y - POOL[1]) / (POOL[3] * k))


ROAD = [(4, -70), (5, -50), (6, -32), (13, -18), (21, -4), (27, 12), (31, 27)]


def road_d(x, y):
    q = Vector((x, y))
    best = 1e9
    for i in range(len(ROAD) - 1):
        a, b_ = Vector(ROAD[i]), Vector(ROAD[i + 1])
        t = max(0, min(1, (q - a).dot(b_ - a) / (b_ - a).length_squared))
        best = min(best, (a + (b_ - a) * t - q).length)
    return best


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ground_z(x, y):
    z = 0.0
    sd = stream_d(x, y)
    if sd < SW + 1.4:
        z = min(z, -1.4 * smooth((SW + 1.4 - sd) / 3.0))
    e = pool_e(x, y)
    if e < 1.1:
        z = min(z, -2.8 * smooth((1.1 - e) / 0.4))
    # low banks at the cliffs' feet, never on the plaza, the road or the ways into the caves
    if y > -58:
        _, fd = nearest(x, y)
        free = min(road_d(x, y) - 6, math.hypot(x - LAIR[0], y - LAIR[1]) - 22, sd - SW - 2, (e - 1.1) * 14)
        if fd < 7 and free > 0:
            z += 1.3 * smooth((7 - fd) / 6) * smooth(free / 4)
    return z


# ---------------------------------------------------------------- cliffs
def openings(s, z):
    """The lowest height the rock may start at over the caves and the fall's notch (None: no limit)."""
    if abs(s - S_CAVE) < 12.6 and z < 23:
        return 23.0
    if abs(s - S_LAIR) < 14.0 and z < 15:
        return 15.0
    return None


def crown(s):
    _, _, h = at(s)
    h += 2.6 * math.sin(s * 0.31) + 1.8 * math.sin(s * 0.77 + 1)
    d = abs(s - S_FALL)
    if d < 6.0:
        h = LIP - 1.0
    return h


def batter(z, s):
    """How far back the face stands at height z: leaning back below, the crown's rock leaning out again."""
    return 0.10 * min(z, 34) + 1.2 * math.sin(s * 0.21 + z * 0.09) - (0.10 * (z - 40) if z > 40 else 0)


def block(m, s0, s1, z0, z1, seed, depth=9.0, bulge=1.8, back=0.0):
    rr = random.Random(seed)
    pts = []
    for s in (s0, s1):
        for z in (z0, z1):
            p, n, _ = at(s)
            o = batter(z, s) + back + rr.uniform(-0.7, 0.7)
            q = p - n * o
            pts.append((q.x, q.y, z + rr.uniform(-0.5, 0.5) * (z > 1)))
            q = p - n * (o + depth)
            pts.append((q.x, q.y, z))
    for _ in range(4):
        s = s0 + (s1 - s0) * rr.uniform(0.12, 0.88)
        z = z0 + (z1 - z0) * rr.uniform(0.1, 0.9)
        p, n, _ = at(s)
        q = p - n * (batter(z, s) + back - rr.uniform(0.2, bulge))
        pts.append((q.x, q.y, z))
    hull(m, pts)


def ledge_moss(s0, s1, z, seed, back=0.0, m='mech'):
    rr = random.Random(seed)
    pts = []
    for t in (0.0, 0.35, 0.7, 1.0):
        s = s0 + (s1 - s0) * t
        p, n, _ = at(s)
        o = batter(z, s) + back
        for dd, dz in ((-1.2, -0.7), (-1.0, 0.35), (rr.uniform(1.4, 2.6), 0.55)):
            q = p - n * (o + dd)
            pts.append((q.x, q.y, z + dz))
    hull(m, pts)


def cliffs():
    global G
    rr = random.Random(41)
    s = 0.0
    k = 0
    marks = [S_FALL - 6.0, S_FALL + 6.0, S_CAVE - 12.4, S_CAVE + 12.4, S_LAIR - 14.0, S_LAIR + 14.0]
    while s < TOTAL - 1:
        w = rr.uniform(6.0, 9.5)
        e = s + w
        for mk in marks:
            if s < mk - 0.5 and e > mk - 3.0:
                e = mk
                break
        if TOTAL - e < 4:
            e = TOTAL
        mid = (s + e) / 2
        G = 'klif_l' if mid < S_FALL + 6 else ('klif_t' if mid < S_CAVE - 12.5 else 'klif_p')
        h = crown(mid)
        base = -1.2
        lim = openings(mid, 1.0)
        z = base if lim is None else lim
        wet = abs(mid - S_FALL) < 11
        push = rr.uniform(-1.6, 1.0)
        while z < h - 0.5:
            t = rr.uniform(9.0, 17.0)
            if h - (z + t) < 6:
                t = h - z
            top = z + t
            back = push + rr.uniform(-1.0, 1.2)
            m = 'skala_m' if wet and z < 40 else rr.choice(('skala', 'skala', 'skala2', 'skala2', 'skala3'))
            block(m, s - 0.35, e + 0.35, z - 0.4, top, 5000 + k, bulge=2.2, back=back)
            if rr.random() < 0.42 and top < h - 1 and not (abs(mid - S_FALL) < 6):
                ledge_moss(s + 0.3, e - 0.3, top, 6000 + k, back=back - 0.5, m=rr.choice(('mech', 'mech2', 'mech3')))
            z = top
            k += 1
        s = e
    # spurs: tall leaning buttresses standing out of the face, for the silhouette
    for i, (sp, w, h, out, m) in enumerate(((0.05, 7, 30, 3.0, 'skala2'), (0.19, 7, 50, 3.6, 'skala3'), (0.325, 6, 63, 2.6, 'skala2'),
                                             (0.55, 6, 65, 3.0, 'skala3'), (0.80, 7, 56, 3.2, 'skala2'),
                                             (0.905, 7, 42, 3.4, 'skala'))):
        sc_ = sp * TOTAL
        G = 'klif_l' if sc_ < S_FALL + 6 else ('klif_t' if sc_ < S_CAVE - 12.5 else 'klif_p')
        zb = -1.0
        for q in (S_LAIR,):
            if abs(sc_ - q) < 18:
                zb = 24.0
        z = zb
        hh = (h - zb) / 3
        for j in range(3):
            ww = w * (1.0 - 0.17 * j)
            block(m if j != 1 else 'skala', sc_ - ww / 2, sc_ + ww / 2, z - 0.4, z + hh, 7000 + i * 5 + j, depth=9, bulge=1.6,
                  back=-out + j * 0.9)
            if j < 2:
                ledge_moss(sc_ - ww / 2, sc_ + ww / 2, z + hh, 7200 + i * 5 + j, back=-out + j * 0.9, m='mech2' if j else 'mech')
            z += hh
    # two overhanging brows under the crown
    for i, (sc_, w, z) in enumerate(((S_FALL - 26, 13, 40), (S_CAVE + 3, 15, 41))):
        G = 'klif_l' if i == 0 else 'klif_p'
        block('skala3', sc_ - w / 2, sc_ + w / 2, z, z + 7, 7400 + i, depth=12, bulge=3.0, back=-4.0)
        ledge_moss(sc_ - w / 2, sc_ + w / 2, z + 7, 7420 + i, back=-3.6, m='mech')


def rim():
    """The crown: turf from the face back, then the outer rock falling to the terrain's plateau."""
    global G
    G = 'korona'
    rr = random.Random(43)
    n = 46
    A, B, C, D = [], [], [], []
    for i in range(n + 1):
        s = TOTAL * i / n
        p, nr, _ = at(s)
        h = crown(s)
        k = min(1.0, min(s, TOTAL - s) / 22.0)      # the arms' ends taper
        o0 = batter(h, s) + 1.2
        w1 = (9.0 + rr.uniform(-1, 1.5)) * (0.55 + 0.45 * k)
        w2 = w1 + rr.uniform(2.5, 4.5)
        w3 = w2 + rr.uniform(1.5, 3.0)
        a, b_, c, d = p - nr * o0, p - nr * (o0 + w1), p - nr * (o0 + w2), p - nr * (o0 + w3)
        A.append((a.x, a.y, h - 0.2))
        B.append((b_.x, b_.y, h + rr.uniform(0.2, 1.6)))
        C.append((c.x, c.y, h * 0.62 + rr.uniform(-3, 3)))
        D.append((d.x, d.y, -1.0))
    for i in range(n):
        mid = (Vector(A[i]) + Vector(B[i + 1])) / 2
        face(('trawa', 'trawa3', 'mech2')[rr.randrange(3)], [A[i], A[i + 1], B[i + 1]], (0, 0, 1))
        face(('trawa', 'trawa2', 'trawa3')[rr.randrange(3)], [A[i], B[i + 1], B[i]], (0, 0, 1))
        _, nr, _ = at(TOTAL * (i + 0.5) / n)
        o = (-nr.x, -nr.y, 0.2)
        ms = ('skala', 'skala2', 'skala3')
        for P, Q in ((B, C), (C, D)):
            face(ms[rr.randrange(3)], [P[i], P[i + 1], Q[i + 1]], o)
            face(ms[rr.randrange(3)], [P[i], Q[i + 1], Q[i]], o)
        del mid
    # caps closing the arms' ends
    for e, o in ((0, (0.2, -1, 0)), (n, (0, -1, 0))):
        face('skala2', [A[e], B[e], C[e], D[e], (A[e][0], A[e][1], -1.0)], o)
    # crags on the crown: groups of leaning stones over the edge
    for i, (s, sz) in enumerate(((0.12, 3.6), (0.24, 4.6), (0.335, 5.4), (0.40, 6.6), (0.435, 5.0), (0.53, 6.0), (0.60, 4.6), (0.70, 5.0), (0.79, 5.2), (0.87, 3.8))):
        ss = s * TOTAL
        p, nr, _ = at(ss)
        h = crown(ss)
        for j in range(3):
            q = p - nr * (batter(h, ss) + 2.6 + 1.7 * j) + Vector((nr.y, -nr.x)) * rr.uniform(-4, 4)
            z = sz * (1.0 - 0.24 * j)
            rock(('skala', 'skala3', 'skala2')[j], (q.x, q.y, h + z * 0.35), (z * 0.62, z * 0.6, z * 1.1), 7600 + i * 3 + j, 12, flat=0.6)
    # the arms' ends: stacked boulders stepping down to the grass
    for i, (x, y, r) in enumerate(((-46, -61, 5.5), (-51, -63, 5.0), (-43.5, -56, 3.8), (39, -40, 5.0), (44, -38, 5.5), (36.5, -35, 3.4))):
        boulder((x, y, -0.6), (r, r * 0.85, r * 0.9), 7700 + i, m='skala2' if i % 2 else 'skala')


def boulder(c, s, seed, moss=True, m='skala2'):
    x, y, z = c
    rock(m, (x, y, z + s[2] * 0.35), s, seed, 13, flat=0.4)
    if moss:
        rr = random.Random(seed + 7)
        rock('mech' if seed % 2 else 'mech2', (x + rr.uniform(-0.15, 0.15) * s[0], y + rr.uniform(-0.15, 0.15) * s[1],
                                               z + s[2] * 1.08), (s[0] * 0.66, s[1] * 0.62, s[2] * 0.3), seed + 3, 9)


# ---------------------------------------------------------------- the lair, the Moss Cave's mouth
def lair():
    global G
    G = 'gawra'
    rr = random.Random(51)
    with place((LAIR[0], LAIR[1], 0), rz=LAIR[2]):
        W, H = 12.5, 13.0
        # lining: side walls narrowing back, back wall, sloping ceiling
        for sx in (-1, 1):
            for i in range(3):
                y0, y1 = -3 + i * 5.4, -3 + (i + 1) * 5.4 + 0.4
                x0, x1 = W - i * 0.9, W - (i + 1) * 0.9
                pts = []
                for x, y in ((x0, y0), (x1, y1)):
                    for z in (-0.8, H * 0.5, H + 1.5):
                        pts.append((sx * (x + rr.uniform(-0.5, 0.4) - (1.3 if z > H else 0)), y, z))
                        pts.append((sx * (x + 4.0), y, z))
                hull('skala_c' if i == 0 else 'ciemny', pts)
        hull('ciemny', [(x, 13.0 + rr.uniform(-0.8, 0.4), z) for x in (-11, -4, 4, 11) for z in (-0.8, 6, 14)] +
             [(x, 15.5, z) for x in (-11, 11) for z in (-0.8, 14)])
        for i in range(3):
            y0, y1 = -2 + i * 5.2, -2 + (i + 1) * 5.2 + 0.3
            zc0, zc1 = H - i * 1.6, H - (i + 1) * 1.6
            hull('skala_c' if i == 0 else 'ciemny', [(x, y, z) for x in (-13, 13) for y, z in ((y0, zc0 + 0.6), (y1, zc1 + 0.6), (y0, H + 4), (y1, H + 4))] +
                 [(rr.uniform(-7, 7), (y0 + y1) / 2, (zc0 + zc1) / 2 - 0.4) for _ in range(3)])
        face('ziemia2', [(-13, -5, 0.04), (13, -5, 0.04), (12, 14, 0.04), (-12, 14, 0.04)], (0, 0, 1))
        # the massive overhanging rock: a tilted slab in two storeys, its nose 11 studs out over the apron
        hull('skala', [(-20, 2, 14), (20, 2, 13.4), (-18, -6, 14.6), (17, -7, 14.2), (-8, -11.5, 16.2), (7, -12, 16),
                       (-19, 2, 22), (19, 2, 21), (-16, -6.5, 21), (15, -7.5, 20.4), (-7, -11, 19.4), (8, -11.4, 19),
                       (0, -12.6, 17.6), (-12, 6, 24), (12, 6, 24)])
        hull('skala3', [(-15, 3, 21), (13, 3, 20.6), (-12, -7, 20.8), (9, -8, 20.2), (-13, 3, 27.5), (11, 3, 26.6),
                        (-9, -5, 25.6), (6, -6, 24.8), (0, -7.4, 23)])
        hull('mech', [(-13, 1, 20.9), (-16.6, -4, 21.0), (-11, -7.6, 20.7), (-13, 0, 22.8), (-15, -4, 22), (-11, -6.6, 21.9)])
        hull('mech2', [(12, 1, 20.8), (16, -3, 20.6), (11, -8.6, 20.0), (4, -11.0, 19.6), (12, 0, 22.4), (14, -4, 21.6), (9, -7.6, 21.4)])
        hull('mech', [(-7, -4, 25.8), (4, -5, 25.2), (9, 1, 26.4), (-10, 1, 27.4), (-6, -3, 27.2), (3, -3, 26.6), (0, 2, 28.4)])
        # the rocks it rests on
        boulder((-16.5, -3.5, -0.5), (5.2, 5.0, 8.2), 511, moss=False, m='skala2')
        boulder((-17.6, 0.5, 6.6), (4.6, 4.6, 5.8), 512, moss=False, m='skala')
        boulder((16.4, -3.0, -0.5), (4.6, 5.2, 7.6), 513, moss=False, m='skala2')
        boulder((16.8, 0.0, 6.4), (4.4, 4.4, 5.6), 514, moss=False, m='skala3')
        boulder((-14.0, -9.0, -0.4), (3.0, 2.6, 2.8), 516)
        curtain((-9.5, -9.6, 15.6), 5.0, 3.6, 521)
        curtain((9.0, -9.6, 15.2), 4.4, 3.2, 522, m='mech')
    G = 'legowisko'
    with place((LAIR[0] - 1.0, LAIR[1] + 3.6, 0.0)):
        # the great bed: a ring of branches round a dished heap of leaves
        hull('liscie2', [(8.4 * math.cos(a), 5.8 * math.sin(a), 0.0) for a in [i * math.tau / 11 for i in range(11)]] +
             [(6.6 * math.cos(a), 4.4 * math.sin(a), 1.15 + 0.2 * math.sin(3 * a)) for a in [i * math.tau / 11 for i in range(11)]])
        hull('liscie', [(5.4 * math.cos(a), 3.6 * math.sin(a), 1.1) for a in [i * math.tau / 9 for i in range(9)]] +
             [(3.4 * math.cos(a), 2.2 * math.sin(a), 1.62) for a in [i * math.tau / 9 for i in range(9)]])
        for k in range(46):
            a = rr.uniform(0, math.tau)
            d = rr.uniform(0.86, 1.08)
            x, y = 8.0 * d * math.cos(a), 5.5 * d * math.sin(a)
            t = a + math.pi / 2 + rr.uniform(-0.5, 0.5)
            L = rr.uniform(1.6, 3.2)
            z = rr.uniform(0.35, 1.35)
            limb(('kora', 'kora2', 'kora_s')[k % 3], (x - math.cos(t) * L, y - math.sin(t) * L * 0.75, z),
                 (x + math.cos(t) * L, y + math.sin(t) * L * 0.75, z + rr.uniform(-0.3, 0.5)), rr.uniform(0.13, 0.26), 0.07, 4)
        for k in range(120):
            a = rr.uniform(0, math.tau)
            d = rr.uniform(0.0, 1.45) ** 0.8
            x, y = 7.6 * d * math.cos(a), 5.2 * d * math.sin(a) - (2.0 if d > 1 else 0)
            z = 1.8 - 0.25 * d if d < 0.55 else (1.35 if d < 0.85 else 0.12)
            leaf(('liscie', 'liscie2', 'liscie3')[k % 3], (x, y, z), rr.uniform(0.45, 0.85), rr)
    # spruce boughs dragged in, a cub's smaller bed beside
    with place((LAIR[0] + 8.0, LAIR[1] - 1.0, 0.0)):
        hull('liscie', [(3.0 * math.cos(a), 2.3 * math.sin(a), 0.0) for a in [i * math.tau / 9 for i in range(9)]] +
             [(1.9 * math.cos(a), 1.4 * math.sin(a), 0.8) for a in [i * math.tau / 9 for i in range(9)]])
        for k in range(14):
            a = rr.uniform(0, math.tau)
            limb('kora_s' if k % 2 else 'kora', (3 * math.cos(a), 2.3 * math.sin(a), 0.4),
                 (3 * math.cos(a + 0.9), 2.3 * math.sin(a + 0.9), 0.7), 0.15, 0.06, 4)
    LIGHTS.append(((LAIR[0], LAIR[1] - 5.0, 8.0), 900, (1.0, 0.84, 0.6)))
    LIGHTS.append(((LAIR[0] + 1.0, LAIR[1] + 5.0, 7.0), 700, (1.0, 0.84, 0.6)))


def leaf(m, c, s, rr):
    a = rr.uniform(0, math.tau)
    x, y, z = c
    u = (math.cos(a) * s, math.sin(a) * s)
    v = (-math.sin(a) * s * 0.5, math.cos(a) * s * 0.5)
    tl = rr.uniform(-0.12, 0.2)
    face(m, [(x - u[0], y - u[1], z), (x + v[0], y + v[1], z + tl), (x + u[0], y + u[1], z), (x - v[0], y - v[1], z + tl * 0.3)], (0, 0, 1))


def curtain(top, w, L, seed, rz=0.0, m='mech2'):
    """Moss hanging off an edge: ragged tongues side by side (sheets, no ropes)."""
    rr = random.Random(seed)
    n = max(2, int(w / 1.3))
    with place(top, rz=rz):
        for i in range(n):
            cx = -w / 2 + (i + 0.5) * w / n
            hw = w / n * 0.62
            l = L * rr.uniform(0.45, 1.0)
            hull(m if i % 3 else ('mech' if m == 'mech2' else 'mech2'),
                 [(cx - hw, -0.1, 0.4), (cx + hw, -0.1, 0.4), (cx, 0.5, 0.3), (cx - hw * 0.8, -0.15, -l * 0.65),
                  (cx + hw * 0.8, -0.15, -l * 0.7), (cx + rr.uniform(-0.2, 0.2), -0.05, -l)])


def moss_cave():
    global G
    G = 'jaskinia'
    rr = random.Random(61)
    HW, H, DP = 10.0, 19.5, 12.0
    with place((CAVE[0], CAVE[1], 0), rz=CAVE[2]):
        for sx in (-1, 1):
            for i in range(2):
                y0, y1 = -0.5 + i * 6.2, -0.5 + (i + 1) * 6.2 + 0.4
                for z0, z1 in ((-0.8, 10), (9.6, 22)):
                    pts = [(sx * (HW + 0.3 + rr.uniform(0.0, 0.8)), y, z) for y in (y0, y1) for z in (z0, z1)]
                    pts += [(sx * (HW + 5.0), y, z) for y in (y0, y1) for z in (z0, z1)]
                    pts.append((sx * (HW + 0.2), (y0 + y1) / 2, (z0 + z1) / 2))
                    hull(('skala_m' if z0 < 5 else 'skala_c') if i == 0 else 'ciemny', pts)
        # the arch: voussoir-like natural stones, highest in the middle
        A = [(-14.5, 17), (-9.5, H + 1.0), (-4.0, 23.6), (3.4, 23.8), (9.8, H + 1.0), (14.5, 16.5)]
        for i in range(len(A) - 1):
            (x0, z0), (x1, z1) = A[i], A[i + 1]
            out = -2.2 - 1.5 * (i in (1, 2, 3)) + rr.uniform(-0.4, 0.4)
            hull(('skala2', 'skala', 'skala3', 'skala', 'skala2')[i],
                 [(x0 - 0.3, out, z0), (x1 + 0.3, out, z1), (x0, 6, z0), (x1, 6, z1), (x0 - 0.5, out + 0.8, z0 + 6.5),
                  (x1 + 0.5, out + 0.8, z1 + 6), (x0, 6, z0 + 7), (x1, 6, z1 + 7), ((x0 + x1) / 2, out - 1.0, (z0 + z1) / 2 + 3)])
        hull('ciemny', [(x, y, z) for x in (-13, 13) for y in (5.5, DP + 1) for z in (21.5, 24)] + [(-3, 9, 20.6), (4, 8, 20.8)])
        face('dno', [(-10.6, -1, 0.05), (10.6, -1, 0.05), (10.6, DP, 0.05), (-10.6, DP, 0.05)], (0, 0, 1))
        for i, x in enumerate((-9.0, -5.0, 0.5, 5.5, 9.0)):
            curtain((x, -3.9 if abs(x) < 7 else -2.9, 20.6 + 2.6 * (1 - (x / 10) ** 2)), 3.6, 2.6 if abs(x) < 6 else 6.0, 620 + i,
                    m='mech2' if i % 2 else 'mech')
        boulder((-13.0, -4.5, -0.4), (3.4, 3.0, 3.6), 631)
        boulder((13.2, -4.6, -0.4), (3.2, 3.4, 4.4), 632)
        boulder((15.6, -7.4, -0.3), (2.0, 1.8, 1.8), 633)
        # an old root over the shoulder of the arch
        root([(-15, -1, 27), (-13.6, -3.4, 20), (-12.6, -3.0, 13), (-13.6, -4.2, 6), (-12.2, -7.0, 0.2)], 0.95, 0.4)
        G = 'mrok'
        face('mrok', [(-11.5, DP, -0.5), (11.5, DP, -0.5), (11.5, DP, 23), (-11.5, DP, 23)], (0, -1, 0))


def root(pts, r0, r1, m='kora', n=5):
    k = len(pts) - 1
    for i in range(k):
        a, b_ = r0 + (r1 - r0) * i / k, r0 + (r1 - r0) * (i + 1) / k
        limb(m, pts[i], pts[i + 1], a, b_, n)


# ---------------------------------------------------------------- water
def water():
    global G
    G = 'wodospad'
    rr = random.Random(71)
    with place((FALL[0], FALL[1], 0), rz=FALL[2]):
        # the bed of the brook on the crown, back to a spring under two boulders
        face('dno', [(-4.8, 1.0, LIP - 0.5), (4.8, 1.0, LIP - 0.5), (3.6, 13, LIP - 0.4), (-3.6, 13, LIP - 0.4)], (0, 0, 1))
        face('woda', [(-4.2, -0.2, LIP), (4.2, -0.2, LIP), (3.0, 12.5, LIP + 0.1), (-3.0, 12.5, LIP + 0.1)], (0, 0, 1))
        boulder((-4.2, 12.6, LIP - 1.5), (4.0, 3.2, 3.6), 711)
        boulder((3.6, 13.2, LIP - 1.5), (3.6, 3.0, 4.4), 712)
        for sx in (-1, 1):
            for j in range(3):
                boulder((sx * (5.6 + 0.5 * j), 0.2 + 3.7 * j, LIP - 1.6), (2.2, 2.6, 2.4 + 0.6 * j), 720 + j + 5 * (sx > 0), moss=j != 0, m='skala_m' if j == 0 else 'skala2')
        # the curtain: lanes of falling water over a ledge at 17, three tones, ragged feet
        up = [(0.6, LIP + 0.05), (-0.9, LIP - 0.3), (-2.2, LIP - 2.6), (-3.1, 32), (-3.7, 25), (-4.1, 17.6)]
        dn = [(-4.1, 17.6), (-6.2, 17.0), (-7.4, 14.2), (-8.1, 8.5), (-8.5, 3.5), (-8.8, -1.6)]
        n = 9
        for prof, hw in ((up, 4.0), (dn, 5.0)):
            off = [rr.uniform(-0.35, 0.35) for _ in range(n)]
            for i in range(n):
                x0, x1 = -hw + 2 * hw * i / n, -hw + 2 * hw * (i + 1) / n
                m = ('woda_j', 'piana', 'woda_p', 'woda_j', 'piana', 'woda_j', 'woda_p', 'piana', 'woda_j')[(i + (prof is dn)) % 9]
                for j in range(len(prof) - 1):
                    (y0, z0), (y1, z1) = prof[j], prof[j + 1]
                    k0, k1 = 1 + 0.02 * j, 1 + 0.02 * (j + 1)
                    d0, d1 = off[i] * (j > 0), off[i]
                    o = (0, -1, 0.3)
                    face(m, [(x0 * k0, y0 + d0, z0), (x1 * k0, y0 + d0, z0), (x1 * k1, y1 + d1, z1), (x0 * k1, y1 + d1, z1)], o)
            # white threads in front of the sheet
            for i in range(5):
                x = -hw * 0.85 + 1.7 * hw * i / 4 + rr.uniform(-0.3, 0.3)
                j = rr.randrange(1, 3)
                (y0, z0), (y1, z1) = prof[j], prof[-1]
                y1 += 0.0
                w = rr.uniform(0.14, 0.26)
                pts_ = prof[j:]
                for q in range(len(pts_) - 1):
                    face('piana', [(x - w, pts_[q][0] - 0.5, pts_[q][1]), (x + w, pts_[q][0] - 0.5, pts_[q][1]),
                                   (x + w * 1.3, pts_[q + 1][0] - 0.5, pts_[q + 1][1]), (x - w * 1.3, pts_[q + 1][0] - 0.5, pts_[q + 1][1])], (0, -1, 0.2))
        # the ledge the water breaks on, dark wet rock behind and beside
        hull('skala_m', [(-7.5, 2, 10), (7.5, 2, 10), (-7, -4.6, 13), (6.6, -5.0, 13.4), (-6.6, -5.2, 16.6), (6.4, -5.6, 16.4),
                         (-7.5, 2, 17.6), (7.5, 2, 17.4), (0, -5.9, 15)])
        for i, (x, y, z, r) in enumerate(((-7.4, -4.4, 15.4, 2.2), (7.4, -4.6, 15.0, 2.4), (-6.2, -5.0, 16.4, 1.2))):
            boulder((x, y, z), (r, r * 0.9, r), 740 + i, m='skala_m')
        for x in (-3.4, -1.2, 1.3, 3.5):
            blob('piana', (x, -5.4 + rr.uniform(-0.3, 0.3), 17.3), (1.3, 0.9, 0.6), 750 + int(x * 3), 8)
        # foot: foam and wet boulders in the pool
        for i in range(9):
            x = -5.2 + i * 1.3
            blob('piana', (x, -9.0 + rr.uniform(-1.0, 0.6), -0.2), (rr.uniform(1.1, 1.7), rr.uniform(0.9, 1.4), rr.uniform(0.6, 1.2)), 760 + i, 8)
        for i, (x, y, r) in enumerate(((-8.0, -6.0, 3.6), (8.2, -6.4, 3.4), (-9.5, -10.5, 2.2), (9.6, -10.6, 2.4), (4.6, -14.5, 1.3))):
            boulder((x, y, -1.6), (r, r * 0.9, r), 780 + i, moss=i > 1, m='skala_m')
    G = 'woda'
    # pool: rings from the bright middle under the fall to the shallows; then the stream
    n = 26
    pc = Vector((POOL[0], POOL[1]))
    ring = []
    for i in range(n):
        a = math.tau * i / n
        k = 1 + 0.06 * math.sin(3 * a + 1) + 0.04 * math.cos(5 * a)
        ring.append((POOL[0] + POOL[2] * k * math.cos(a), POOL[1] + POOL[3] * k * math.sin(a)))
    zt = -0.55
    mid = [(pc.x + (x - pc.x) * 0.72, pc.y + (y - pc.y) * 0.72) for x, y in ring]
    for i in range(n):
        j = (i + 1) % n
        face('woda_p', [(*ring[i], zt), (*ring[j], zt), (*mid[j], zt), (*mid[i], zt)], (0, 0, 1))
        face('woda', [(*mid[i], zt), (*mid[j], zt), (pc.x, pc.y, zt)], (0, 0, 1))
    pts = spline([(x, y, 0) for x, y in STREAM], 4)
    L, Rr = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        w = SW + 0.7 * math.sin(i * 1.3)
        zz = zt - 0.02 - 0.004 * i
        L.append((p.x + d.y * w, p.y - d.x * w, zz))
        Rr.append((p.x - d.y * w, p.y + d.x * w, zz))
    for i in range(len(pts) - 1):
        face('woda_p', [L[i], L[i + 1], Rr[i + 1], Rr[i]], (0, 0, 1))
    # ripples, white water over the shallow stones, foam ring under the fall
    fx = FALL[0] + 9.5 * math.sin(FALL[2])
    fy = FALL[1] - 9.5 * math.cos(FALL[2])
    for r, w in ((7.4, 0.5), (10.2, 0.35)):
        for i in range(12):
            a0, a1 = math.tau * i / 12 + 0.05, math.tau * (i + 0.72) / 12
            q = [(fx + rad * math.cos(a) * 1.15, fy + rad * math.sin(a)) for rad, a in ((r, a0), (r, a1), (r + w, a1), (r + w, a0))]
            if all(pool_e(*c) < 0.96 for c in q):
                face('piana', [(*c, zt + 0.05) for c in q], (0, 0, 1))
    for i in range(20):
        k = rr.randrange(1, len(pts) - 1)
        p = pts[k]
        d = (pts[k + 1] - pts[k - 1]).normalized()
        o = rr.uniform(-3.2, 3.2)
        c = (p.x + d.y * o, p.y - d.x * o)
        s = rr.uniform(0.8, 1.9)
        face('woda_j' if i % 3 else 'piana', [(c[0] - d.x * s, c[1] - d.y * s, zt + 0.05), (c[0] + d.y * 0.16, c[1] - d.x * 0.16, zt + 0.05),
                                              (c[0] + d.x * s, c[1] + d.y * s, zt + 0.05), (c[0] - d.y * 0.16, c[1] + d.x * 0.16, zt + 0.05)], (0, 0, 1))


# ---------------------------------------------------------------- the floor
def floor():
    global G
    G = 'dno'
    rr = random.Random(81)
    st = 3.2
    X0, X1, Y0, Y1 = -58, 52, -66, 58
    nx, ny = int((X1 - X0) / st), int((Y1 - Y0) / st)
    V = []
    for i in range(nx + 1):
        V.append([])
        for j in range(ny + 1):
            x, y = X0 + i * st + rr.uniform(-0.9, 0.9), Y0 + j * st + rr.uniform(-0.9, 0.9)
            V[i].append((x, y, ground_z(x, y)))

    def inside(x, y):
        s, d = nearest(x, y)
        if y < -36:
            return x < 39 + 0.10 * (y + 36) and (d > -3.5 or s < 8 and x > -48)
        return d > -4.5

    for i in range(nx):
        for j in range(ny):
            q = [V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]]
            cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            if not inside(cx, cy) or (abs(cx - LAIR[0]) < 11 and cy > 47):
                continue
            for t in (([0, 1, 2], [0, 2, 3]) if (i + j) % 2 else ([0, 1, 3], [1, 2, 3])):
                p = [q[k] for k in t]
                mx, my = sum(a[0] for a in p) / 3, sum(a[1] for a in p) / 3
                sd, e, rd = stream_d(mx, my), pool_e(mx, my), road_d(mx, my)
                pl = math.hypot(mx - PLAZA[0], my - PLAZA[1])
                j_ = rr.uniform(-1, 1)
                if sd < SW - 0.6 or e < 0.92:
                    m = 'dno' if rr.random() < 0.6 else 'zwir2'
                elif sd < SW + 1.6 + j_ or e < 1.12 + 0.05 * j_:
                    m = rr.choice(('zwir', 'zwir', 'piasek', 'zwir2'))
                elif rd < 3.0 + 0.7 * j_ or (my > 33 and abs(mx - LAIR[0]) < 12 + j_):
                    m = 'ziemia'
                elif rd < 4.3 + j_ or pl < 7 + 3 * j_:
                    m = 'ziemia2' if rr.random() < 0.4 else 'trawa2'
                else:
                    m = rr.choice(('trawa', 'trawa', 'trawa2', 'trawa3'))
                face(m, p, (0, 0, 1))


# ---------------------------------------------------------------- trees and wood
def scree():
    global G
    G = 'glazy'
    rr = random.Random(87)
    for i in range(34):
        s = rr.uniform(4, TOTAL - 4)
        if min(abs(s - S_FALL) - 10, abs(s - S_LAIR) - 20, abs(s - S_CAVE) - 15) < 0:
            continue
        p, n, _ = at(s)
        q = p + n * rr.uniform(0.2, 3.2)
        if stream_d(q.x, q.y) < SW + 1:
            continue
        r = rr.uniform(0.8, 2.2)
        rock(('skala', 'skala2', 'skala3')[i % 3], (q.x, q.y, ground_z(q.x, q.y) + r * 0.15), (r, r * 0.8, r * 0.75), 870 + i, 10)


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


def oak(x, y, z, h, seed, lean=(0, 0)):
    """An old oak: a thick twisted trunk, root flare, three boughs and a broad lumpy canopy."""
    rr = random.Random(seed)
    p0 = Vector((x, y, z - 0.8))
    p1 = Vector((x + lean[0] * 0.5, y + lean[1] * 0.5, z + h * 0.28))
    p2 = Vector((x + lean[0], y + lean[1], z + h * 0.5))
    limb('kora', p0, p1, h * 0.085, h * 0.062, 7)
    limb('kora', p1, p2, h * 0.064, h * 0.045, 7)
    for k in range(4):
        a = k * 1.6 + rr.uniform(-0.3, 0.3)
        limb('kora2', (x + math.cos(a) * h * 0.02, y + math.sin(a) * h * 0.02, z + h * 0.07),
             (x + math.cos(a) * h * 0.17, y + math.sin(a) * h * 0.17, z - 0.5), h * 0.045, h * 0.014, 5)
    for k in range(4):
        a = seed + k * math.tau / 4 + rr.uniform(-0.3, 0.3)
        e = p2 + Vector((math.cos(a) * h * 0.23, math.sin(a) * h * 0.23, h * rr.uniform(0.12, 0.22)))
        limb('kora', p2 - Vector((0, 0, h * 0.06 * k * 0.6)), e, h * 0.034, h * 0.015, 5)
        s = h * rr.uniform(0.19, 0.25)
        rock(('lisc', 'lisc2', 'lisc3')[k % 3], e + Vector((0, 0, h * 0.05)), (s, s, s * 0.72), seed * 7 + k, 16, flat=0.55)
    s = h * 0.25
    rock('lisc2', p2 + Vector((0, 0, h * 0.34)), (s, s, s * 0.8), seed * 7 + 9, 16, flat=0.55)


def trees():
    global G
    G = 'swierki'
    rr = random.Random(91)
    for i, (s, o, h) in enumerate(((0.045, 6, 15), (0.10, 7, 21), (0.165, 6.5, 24), (0.225, 8, 19), (0.275, 6, 26), (0.345, 9, 23),
                                   (0.42, 8, 25), (0.475, 7, 21), (0.515, 6.5, 27), (0.575, 8, 22), (0.64, 6, 25), (0.725, 8, 22),
                                   (0.775, 6, 25), (0.84, 7, 20), (0.90, 6, 22), (0.955, 5, 15))):
        ss = s * TOTAL
        p, n, _ = at(ss)
        h0 = crown(ss)
        q = p - n * (batter(h0, ss) + o)
        spruce(q.x, q.y, h0 + 0.2, h, 900 + i)
    for i, (x, y, h) in enumerate(((-47.5, -42, 17), (-48, -8, 14), (40.0, 6, 13), (41, -21, 16))):
        spruce(x, y, 0.2, h, 950 + i)
    # small spruces and shrubs holding on to the ledges
    for i, (s, z, h) in enumerate(((0.085, 14, 8), (0.155, 27, 9), (0.215, 38, 8), (0.262, 20, 7), (0.445, 36, 9), (0.505, 46, 8), (0.585, 35, 9), (0.745, 31, 9), (0.81, 22, 8), (0.88, 14, 7))):
        ss = s * TOTAL
        p, n, _ = at(ss)
        q = p - n * (batter(z, ss) - 1.5)
        rock('skala2', (q.x, q.y, z - 1.0), (2.8, 2.6, 1.7), 960 + i, 11)
        rock('mech', (q.x, q.y, z + 0.3), (2.2, 2.0, 0.7), 975 + i, 9)
        spruce(q.x, q.y, z + 0.4, h, 990 + i)
    G = 'deby'
    for i, (s, o, h, ln) in enumerate(((0.135, 5.0, 19, 2.6), (0.31, 5.4, 21, 2.0), (0.55, 6.0, 22, 2.4), (0.69, 5.0, 20, 2.2), (0.865, 5.0, 18, 2.6))):
        ss = s * TOTAL
        p, n, _ = at(ss)
        h0 = crown(ss)
        q = p - n * (batter(h0, ss) + o)
        oak(q.x, q.y, h0 + 0.2, h, 31 + i, (n.x * ln, n.y * ln))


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


def clawed(x, y, h, r, a0, seed, stub=True):
    """A clawed trunk: a dead standing pine, the bark torn off in strips, marks at two heights."""
    rr = random.Random(seed)
    limb('kora_s', (x, y, -0.8), (x, y, h * 0.62), r * 1.08, r * 0.94, 8)
    for k in range(6):       # the snapped top: long splinters of different heights
        a = k * math.tau / 6 + 0.2
        w = 0.62
        hull('kora_s' if k % 3 else 'drewno_j', [(x + q * r * math.cos(a + da), y + q * r * math.sin(a + da), h * 0.60) for q in (0.25, 0.93) for da in (-w, w)] +
             [(x + 0.72 * r * math.cos(a), y + 0.72 * r * math.sin(a), h * rr.uniform(0.70, 1.0))])
    for k in range(5):
        a = k * math.tau / 5 + 0.4
        limb('kora', (x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a), 1.2), (x + 2.1 * r * math.cos(a), y + 2.1 * r * math.sin(a), -0.5), r * 0.45, r * 0.16, 5)
    gouges(x, y, r, h * 0.56, a0, seed, 4, h * 0.2)
    gouges(x, y, r * 1.03, h * 0.31, a0 + 0.5, seed + 1, 4, h * 0.17)
    if stub:
        a = a0 + 2.3
        limb('kora', (x, y, h * 0.5), (x + math.cos(a) * 2.8, y + math.sin(a) * 2.8, h * 0.62), 0.4, 0.1, 5)
    for k in range(3):       # torn bark at the foot
        a = a0 + rr.uniform(-0.8, 0.8)
        d = r + rr.uniform(1.2, 2.4)
        box('kora_s', (x + d * math.cos(a), y + d * math.sin(a), 0.2), (1.3, 0.4, 0.15), (0.1, 0.1, rr.uniform(0, 3)))


def log(a, b_, r0, r1, seed, plate=False, stubs=3, m='kora'):
    a, b_ = Vector(a), Vector(b_)
    rr = random.Random(seed)
    d = (b_ - a)
    k = 3
    for i in range(k):
        p, q = a + d * (i / k), a + d * ((i + 1) / k)
        limb(m if i % 2 == 0 else 'kora2', p, q, r0 + (r1 - r0) * i / k, r0 + (r1 - r0) * (i + 1) / k, 8)
    u = d.normalized()
    limb('drewno_j', b_ - u * 0.1, b_ + u * 0.12, r1 * 0.86, r1 * 0.82, 8)
    side = Vector((-u.y, u.x, 0))
    # moss along the top, broken branches
    for i in range(3):
        c = a + d * (0.2 + 0.28 * i) + Vector((0, 0, (r0 + (r1 - r0) * (0.2 + 0.28 * i)) * 0.86))
        L = rr.uniform(1.6, 3.0)
        hull('mech' if i % 2 else 'mech2', [c + u * sx * L * kx + side * sy * r1 * 0.62 + Vector((0, 0, dz))
                                            for sx in (-1, 1) for sy in (-1, 1) for kx, dz in ((1, -0.15), (0.7, 0.28))])
    for i in range(stubs):
        c = a + d * rr.uniform(0.25, 0.9)
        v = (side * rr.choice((-1, 1)) + Vector((0, 0, rr.uniform(0.3, 1.0)))).normalized() + u * 0.4
        limb('kora_s', c, c + v * rr.uniform(2.4, 3.8), 0.3, 0.08, 5)
    if plate:
        # the torn root plate
        c = a - u * 0.4
        up = Vector((0, 0, 1))
        hull('ziemia2', [c - u * dx + side * 3.0 * math.cos(t) * kk + up * 3.0 * math.sin(t) * kk for t in [i * math.tau / 8 for i in range(8)] for dx, kk in ((0, 0.8), (1.0, 1.0))])
        for i in range(9):
            t = i * math.tau / 9
            p = c - u * 0.8 + side * 2.2 * math.cos(t) + up * 2.2 * math.sin(t)
            limb('kora2', p, p + (side * math.cos(t) + up * math.sin(t)) * rr.uniform(1.6, 2.8) - u * rr.uniform(0.4, 1.4), 0.32, 0.07, 5)


def wood():
    global G
    G = 'pnie'
    clawed(-23.5, -60.0, 16, 1.5, -0.9, 111)
    clawed(31.0, -28.5, 15, 1.4, -2.3, 112)
    clawed(18.5, 27.0, 13, 1.3, -1.9, 113)
    clawed(-44.0, 9.5, 14, 1.3, -0.9, 114)
    # the natural bridge: a fallen giant from bank to bank, the walkable top at 3.4
    log((-46.0, -30.5, 2.1), (-19.5, -24.0, 1.7), 2.0, 1.45, 121, plate=True, stubs=3)
    boulder((-26.6, -27.2, -0.6), (2.2, 2.2, 1.5), 124)
    boulder((-42.0, -31.2, -0.4), (2.4, 2.0, 1.4), 125)
    log((25.0, -44.0, 1.2), (34.5, -31.5, 1.2), 1.35, 1.05, 122, plate=False, stubs=3)
    log((-11.5, 34.0, 1.0), (-17.5, 28.8, 0.9), 1.1, 0.8, 123, stubs=1)
    # a stump gnawed for grubs
    for x, y, r, h in ((14.0, 35.5, 1.6, 1.8), (-41.5, -50.5, 1.7, 2.0)):
        cyl('kora', (x, y, -0.4), r * 1.25, h, 8, r)
        cyl('drewno_j', (x, y, h - 0.42), r * 0.88, 0.12, 8)


# ---------------------------------------------------------------- the honey tree
def comb(c, w, h, rot, seed, cells=9):
    """A slab of honeycomb: an amber plate with darker cells on its face (local -Y)."""
    rr = random.Random(seed)
    with place(c, rz=rot[2], rx=rot[0], ry=rot[1]):
        n = 9
        pts = []
        for i in range(n):
            a = math.tau * i / n
            k = rr.uniform(0.86, 1.05)
            for y in (-0.22, 0.22):
                pts.append((w * k * math.cos(a), y, h * k * math.sin(a)))
        hull('plaster', pts)
        got = 0
        for i in range(-3, 4):
            for j in range(-4, 5):
                x, z = i * 0.62, j * 0.54 + (0.27 if i % 2 else 0)
                if (x / w) ** 2 + (z / h) ** 2 < 0.62 and got < cells:
                    got += 1
                    face('plaster2' if (i * 3 + j) % 4 else 'miod2', [(x + 0.24 * math.cos(a), -0.245, z + 0.24 * math.sin(a)) for a in [q * math.tau / 6 for q in range(6)]], (0, -1, 0))


def drip(x, y, z0, z1, r, seed):
    """A thread of honey running down, fat at its end."""
    rr = random.Random(seed)
    hull('miod', [(x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a), z0) for a in (0.5, 2.6, 4.7)] +
         [(x + r * math.cos(a), y + r * math.sin(a), z1 + r * 1.2) for a in (0.2, 1.8, 3.3, 4.9)] + [(x + rr.uniform(-0.05, 0.05), y, z1)])


def puddle(c, r, seed, m='miod'):
    rr = random.Random(seed)
    n = 10
    pts = [(c[0] + r * rr.uniform(0.7, 1.15) * math.cos(math.tau * i / n), c[1] + 0.75 * r * rr.uniform(0.7, 1.15) * math.sin(math.tau * i / n)) for i in range(n)]
    hull(m, [(x, y, c[2]) for x, y in pts] + [(c[0] + (x - c[0]) * 0.7, c[1] + (y - c[1]) * 0.7, c[2] + 0.2) for x, y in pts])


def nest(c, r, rot, seed, cut=0.35):
    """A wild bees' nest torn open: banded papery shell (the lower part), combs and honey inside."""
    rr = random.Random(seed)
    n = 9
    with place(c, rz=rot[2], rx=rot[0], ry=rot[1]):
        prof = [(-1.0, 0.35), (-0.7, 0.78), (-0.25, 1.0), (cut, 0.96)]
        rings = []
        for z, k in prof:
            rings.append([(r * k * math.cos(math.tau * i / n), r * k * math.sin(math.tau * i / n), r * z + (rr.uniform(-0.35, 0.35) * r if z == cut else 0)) for i in range(n)])
        for q in range(3):
            for i in range(n):
                j = (i + 1) % n
                p = [rings[q][i], rings[q][j], rings[q + 1][j], rings[q + 1][i]]
                o = Vector(p[0]) + Vector(p[2])
                face('ul' if q % 2 == 0 else 'ul2', p, (o.x, o.y, -0.2))
                if q == 2:
                    face('plaster2', p, (-o.x, -o.y, 0.2))
        face('ul2', rings[0], (0, 0, -1))
        hull('miod', [(x * 0.93, y * 0.93, -0.1 * r) for x, y, _ in rings[2]] + [(x * 0.8, y * 0.8, 0.02 * r) for x, y, _ in rings[2]])
        for k in (-1, 0, 1):
            comb((k * r * 0.42, 0.0, r * 0.28), r * 0.55, r * 0.5, (0.12 * k, 0, 1.35 + 0.2 * k), seed + 5 + k, 5)


HT = (35.5, -11.0)


def honey_tree():
    global G
    G = 'barc'
    rr = random.Random(131)
    with place((HT[0], HT[1], 0), rz=math.radians(-62)):       # the hollow (local -Y) looks to the plaza
        R0, n = 4.0, 12
        def rad(z):
            return R0 * (1.32 if z < 1 else 1.0 if z < 9 else 0.86)
        zs = [-0.8, 4.0, 10.0, 16.0]
        tops = [rr.uniform(18, 24) for _ in range(n + 1)]
        for i in range(n):
            a0, a1 = math.tau * (i - 0.03) / n - math.pi / 2, math.tau * (i + 1.03) / n - math.pi / 2
            mid = (a0 + a1) / 2
            front = abs(math.atan2(math.sin(mid + math.pi / 2), math.cos(mid + math.pi / 2)))
            for q in range(4):
                z0 = zs[q]
                z1 = zs[q + 1] if q < 3 else None
                if front < 0.62 and 0 < q < 3:
                    continue                                   # the hollow, z 4..16
                pts = []
                for a in (a0, a1):
                    for rin in (0, 1.0):
                        for z in (z0, z1 if z1 else (tops[i] if a == a0 else tops[i + 1])):
                            rr_ = rad(z) * (1.0 + 0.05 * math.sin(a * 3)) - rin * (1.0 if z > 0 else 1.0)
                            pts.append((rr_ * math.cos(a), rr_ * math.sin(a), z))
                hull(('kora', 'kora2', 'kora_s')[(i + q) % 3] if q < 3 else ('kora_s' if i % 2 else 'kora'), pts)
        # rotten dark inside, floor of the hollow
        cyl('prochno', (0, 0.4, 3.2), 3.05, 0.9, 10)
        hull('prochno', [(3.0 * math.cos(a), 2.95 * math.sin(a), z) for a in [math.pi * i / 6 for i in range(7)] for z in (3.5, 17)] +
             [(2.2 * math.cos(a), 1.7 * math.sin(a) + 0.4, z) for a in (0.4, 1.57, 2.7) for z in (3.5, 17)])
        # roots and two dead boughs up
        for k in range(7):
            a = -math.pi / 2 + 0.55 + k * (math.tau - 1.1) / 6
            root([(3.6 * math.cos(a), 3.6 * math.sin(a), 2.6), (5.4 * math.cos(a), 5.4 * math.sin(a), 0.9), (8.2 * math.cos(a + 0.15), 8.2 * math.sin(a + 0.15), -0.5)], 1.2, 0.35, 'kora2' if k % 2 else 'kora')
        root([(2.2, 1.6, 17), (5.0, 3.0, 22), (6.0, 2.4, 27), (9.0, 4.0, 30)], 1.35, 0.25, 'kora')
        root([(5.4, 2.8, 23.5), (8.2, 0.4, 25.5), (9.4, -1.8, 29)], 0.7, 0.15, 'kora2')
        root([(-2.4, 0.8, 16), (-5.6, 1.0, 20), (-7.2, 2.4, 25.5)], 1.2, 0.2, 'kora_s')
        root([(-5.4, 1.0, 19.8), (-8.8, -0.6, 21.5)], 0.6, 0.12, 'kora')
        # combs hanging in the hollow, torn; honey down the lip and the trunk
        comb((-1.35, -1.5, 12.6), 1.25, 2.5, (0.05, 0.05, 0.25), 1311, 14)
        comb((0.5, -1.0, 11.8), 1.45, 3.2, (0.0, -0.04, -0.1), 1312, 16)
        comb((1.9, -1.7, 13.2), 1.0, 1.9, (0.05, 0.1, -0.35), 1313, 9)
        comb((-0.6, -1.9, 6.2), 1.3, 1.2, (0.5, 0.3, 0.2), 1314, 8)
        for i, (x, z0, z1, r) in enumerate(((-1.9, 10.6, 7.6, 0.2), (-0.9, 10.4, 5.4, 0.26), (0.2, 9.0, 4.6, 0.24), (0.9, 8.9, 6.4, 0.2), (1.9, 11.6, 8.4, 0.2))):
            drip(x, -1.6, z0, z1, r, 1320 + i)
        puddle((0.0, -1.7, 4.1), 1.9, 1330)
        hull('miod', [(x, y, z) for x, z1 in ((-2.0, 3.0), (-1.0, 2.5), (0.3, 2.1), (1.2, 2.6), (2.0, 3.1)) for y, z in ((-3.0, 4.35), (-4.35, 4.2), (-4.75, z1), (-4.1, z1))])
        for i, (x, z1, r) in enumerate(((-1.75, 1.5, 0.3), (-0.95, 0.3, 0.36), (-0.1, 0.9, 0.3), (0.55, -0.1, 0.44), (1.35, 1.1, 0.32), (1.9, 2.0, 0.22))):
            hull('miod' if i % 3 else 'miod2', [(x - r * 1.5, -4.5, 3.4), (x + r * 1.5, -4.5, 3.4), (x, -4.86, 3.2), (x - r * 0.55, -4.75, z1 + 1.1), (x + r * 0.55, -4.75, z1 + 1.1),
                          (x - r, -5.0, z1 + 0.35), (x + r, -5.0, z1 + 0.35), (x, -5.45, z1 + 0.35), (x, -5.1, z1), (x, -4.2, z1 + 0.4)])
        puddle((0.3, -7.2, 0.02), 2.5, 1331)
        puddle((-3.0, -8.4, 0.02), 1.1, 1332, 'miod2')
        # smashed nests on the ground and one still in the crook of the bough
        nest((-3.6, -9.8, 1.35), 1.9, (0.5, -0.35, 0.4), 1340)
        nest((4.6, -8.2, 1.2), 1.6, (-0.7, 0.7, 1.2), 1341, 0.2)
        nest((-7.2, 0.4, 23.0), 1.7, (0.6, 0.1, 0), 1342, 0.3)
        comb((1.9, -10.6, 0.35), 1.5, 1.1, (-1.35, 0.05, 0.6), 1343, 10)
        comb((-6.6, -7.6, 0.3), 1.2, 0.9, (-1.4, 0.1, -0.5), 1344, 8)
        for k in range(12):          # torn shell
            a = rr.uniform(-2.7, -0.4)
            d = rr.uniform(6.5, 12.0)
            x, y = d * math.cos(a), d * math.sin(a)
            face('ul' if k % 2 else 'ul2', [(x + 0.6 * math.cos(t), y + 0.45 * math.sin(t), 0.08 + rr.uniform(0, 0.3)) for t in (0, 1.4, 2.8, 4.4)], (0, 0, 1))
        gouges(0, 0, 3.55, 14.6, -math.pi / 2 - 1.35, 1350, 4, 5.0)
        gouges(0, 0, 4.0, 8.5, -math.pi / 2 + 0.85, 1351, 4, 4.0)
        # bracket fungi
        for k, (a, z, r) in enumerate(((0.3, 5.5, 1.0), (0.45, 7.4, 0.8), (0.2, 9.0, 0.6))):
            hull('huba', [(3.7 * math.cos(a) + r * math.cos(t), 3.7 * math.sin(a) + r * math.sin(t), z + dz) for t in [i * math.tau / 7 for i in range(7)] for dz in (0, 0.28)])
        LIGHTS.append((tuple(XF @ Vector((0, -5.0, 8.5))), 230, (1.0, 0.68, 0.25)))


# ---------------------------------------------------------------- bushes, stones, bones, small plants
def berry_bush(x, y, s, seed):
    rr = random.Random(seed)
    z = ground_z(x, y)
    parts = []
    for k in range(3):
        a = seed + k * 2.1
        c = (x + math.cos(a) * s * 0.62 * (k > 0), y + math.sin(a) * s * 0.62 * (k > 0), z + s * (0.62 if k == 0 else 0.46))
        r = s * (0.95 if k == 0 else 0.7)
        rock(('lisc3', 'lisc', 'trawa2')[k], c, (r, r, r * 0.85), seed * 5 + k, 13)
        parts.append((c, r))
    for k in range(16):
        c, r = parts[k % 3]
        a, el = rr.uniform(0, math.tau), rr.uniform(0.05, 1.2)
        q = Vector(c) + Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el) * 0.85)) * r * 0.86
        t = rr.uniform(0.17, 0.25) * min(1.4, s / 1.6)
        hull('jagoda' if k % 3 else 'jagoda2', [q + Vector(v) * t for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])


def fern(x, y, s, seed):
    rr = random.Random(seed)
    z = ground_z(x, y)
    for k in range(6):
        a = k * math.tau / 6 + rr.uniform(-0.3, 0.3)
        c, sn = math.cos(a), math.sin(a)
        L = s * rr.uniform(0.8, 1.15)
        w = 0.26 * s
        p1 = (x + c * L * 0.55, y + sn * L * 0.55, z + 0.62 * s)
        p2 = (x + c * L, y + sn * L, z + 0.32 * s)
        m = 'lisc2' if k % 2 else 'mech2'
        face(m, [(x, y, z), (p1[0] - sn * w, p1[1] + c * w, p1[2]), (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))
        face(m, [(p1[0] - sn * w, p1[1] + c * w, p1[2]), p2, (p1[0] + sn * w, p1[1] - c * w, p1[2])], (0, 0, 1))


def tuft(x, y, s, seed, flower=None):
    rr = random.Random(seed)
    z = ground_z(x, y)
    for k in range(4):
        a = k * 1.57 + rr.uniform(-0.4, 0.4)
        t = Vector((x + math.cos(a) * s * 0.45, y + math.sin(a) * s * 0.45, z + s * rr.uniform(0.8, 1.2)))
        b0 = Vector((x + math.cos(a) * 0.1, y + math.sin(a) * 0.1, z - 0.1))
        d = Vector((-math.sin(a), math.cos(a), 0)) * 0.13 * s
        hull('trawa3' if k % 2 else 'trawa', [b0 + d, b0 - d, b0 + Vector((math.cos(a), math.sin(a), 0)) * 0.12, t])
    if flower:
        for k in range(3):
            a = rr.uniform(0, 6.28)
            q = Vector((x + math.cos(a) * s * 0.7, y + math.sin(a) * s * 0.7, z + s * 0.8))
            hull(flower, [q + Vector(v) * 0.2 for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 0.8))])


def fish(x, y, z, rz, s):
    """Clean fish bones: skull, spine, ribs, tail fin."""
    with place((x, y, z), rz=rz):
        hull('kosc2', [(-1.2 * s, 0, 0.03), (1.3 * s, 0, 0.03), (-1.2 * s, 0.09 * s, 0.14), (1.3 * s, 0.07 * s, 0.14), (0, 0, 0.26 * s)])
        for i in range(5):
            xx = -0.75 * s + i * 0.42 * s
            w = 0.62 * s * (1 - 0.14 * i)
            for sy in (-1, 1):
                hull('kosc', [(xx, 0, 0.14), (xx + 0.12 * s, 0, 0.14), (xx + 0.05 * s, 0, 0.26), (xx + 0.32 * s, sy * w, 0.05)])
        hull('kosc', [(-1.15 * s, sy * 0.4 * s, zz) for sy in (-1, 1) for zz in (0.03, 0.5 * s)] + [(-2.0 * s, 0, 0.05), (-2.0 * s, 0, 0.2)])
        for sy in (-1, 1):
            box('oczodol', (-1.5 * s, sy * 0.27 * s, 0.28 * s), (0.18 * s, 0.1 * s, 0.16 * s))
        hull('kosc2', [(1.25 * s, 0, 0.04), (1.25 * s, 0, 0.2), (2.1 * s, 0.6 * s, 0.06), (1.8 * s, 0, 0.1), (2.1 * s, -0.6 * s, 0.06)])


def small():
    global G
    G = 'glazy'
    for i, (x, y, r) in enumerate(((-13.5, 5.0, 3.2), (-9.0, 25.0, 2.6), (-41.0, 14.5, 3.0), (-43.5, 2.0, 3.8), (37.0, -26.5, 2.8), (-26.0, -9.0, 2.0),
                                   (-41.5, -14.5, 2.6), (-27.5, -57.0, 2.8), (26.5, -52.0, 3.0), (40.5, 12.0, 3.2), (13.5, 39.5, 2.4), (-44.5, -51.0, 3.0),
                                   (30.5, -23.0, 1.6), (22.0, -48.5, 1.6), (-24.0, 1.5, 1.5), (-10.5, 21.5, 1.3))):
        boulder((x, y, ground_z(x, y) - 0.3), (r, r * 0.86, r * 0.8), 1400 + i, m=('skala', 'skala2', 'skala3')[i % 3])
    rr = random.Random(141)
    for i in range(26):       # stones in the stream and round the pool
        if i < 14:
            t = rr.uniform(0.1, 4.6)
            a, b_ = Vector(STREAM[int(t)]), Vector(STREAM[int(t) + 1])
            p = a + (b_ - a) * (t - int(t))
            x, y = p.x + rr.choice((-1, 1)) * rr.uniform(2.6, 5.4), p.y
            if abs(y + 45) < 4:
                continue
        else:
            a = rr.uniform(-2.6, 0.9)
            x, y = POOL[0] + POOL[2] * 1.06 * math.cos(a), POOL[1] + POOL[3] * 1.06 * math.sin(a)
        r = rr.uniform(0.5, 1.15)
        rock('zwir2' if i % 2 else 'skala2', (x, y, ground_z(x, y) + r * 0.2), (r, r * 0.8, r * 0.6), 1450 + i, 9)
    G = 'krzewy'
    for i, (x, y, s) in enumerate(((-16.0, 9.5, 2.0), (-41.5, -38.0, 2.3), (29.5, -39.0, 2.2), (39.0, -1.5, 2.2), (38.5, 7.5, 1.7), (-23.0, -52.5, 2.0),
                                   (27.0, 20.0, 1.7), (-44.5, -17.5, 1.9), (31.5, -46.0, 1.8))):
        berry_bush(x, y, s, 1500 + i)
    G = 'kosci'
    fish(-9.0, 14.0, 0.05, 0.5, 1.2)
    fish(-11.5, 10.5, 0.05, 2.3, 0.95)
    fish(-6.5, 17.5, 0.05, -0.8, 1.05)
    fish(-10.0, 17.8, 0.05, 1.5, 0.8)
    fish(8.0, 33.0, 0.08, 0.9, 1.1)
    # old clean bones by the lair: a long bone pair, a bleached deer skull (no blood)
    for i, (x, y, a) in enumerate(((-7.0, 33.5, 0.4), (-5.4, 32.2, 1.4), (10.2, 30.5, 2.2), (6.0, 36.5, 0.2))):
        with place((x, y, 0.22), rz=a):
            limb('kosc', (-1.3, 0, 0), (1.3, 0, 0), 0.17, 0.15, 5)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    blob('kosc2', (sx * 1.35, sy * 0.16, 0.02), (0.24, 0.2, 0.2), 1560 + i, 6)
    with place((10.8, 35.0, 0.1), rz=0.7):
        hull('kosc', [(-0.55, 0.5, 0), (0.55, 0.5, 0), (-0.5, 0.4, 0.95), (0.5, 0.4, 0.95), (-0.55, -0.4, 0.8), (0.55, -0.4, 0.8), (-0.24, -2.0, 0.05), (0.24, -2.0, 0.05), (0, -1.9, 0.4)])
        for sx in (-1, 1):
            box('oczodol', (sx * 0.45, -0.35, 0.6), (0.24, 0.3, 0.26))
            root([(sx * 0.4, 0.4, 0.85), (sx * 1.1, 0.9, 1.7), (sx * 1.5, 0.6, 2.7)], 0.13, 0.05, 'kosc2', 4)
            limb('kosc2', (sx * 1.1, 0.9, 1.7), (sx * 1.9, 1.3, 2.2), 0.08, 0.03, 4)
    G = 'runo'

    def free(x, y, pad=0.0):
        s, d = nearest(x, y)
        return (d > 2.0 and math.hypot(x - PLAZA[0], y - PLAZA[1]) > PLAZA[2] + pad and road_d(x, y) > 4.5 and stream_d(x, y) > SW + 1.4
                and pool_e(x, y) > 1.12 and math.hypot(x - HT[0], y - HT[1]) > 9 and not (abs(x - LAIR[0]) < 14 and y > 33)
                and not (abs(x - 4.5) < 6 and y < -20) and math.hypot(x - CAVE[0], y - CAVE[1]) > 13)
    n = k = 0
    while n < 118 and k < 4000:
        k += 1
        x, y = rr.uniform(-52, 44), rr.uniform(-62, 40)
        s, d = nearest(x, y)
        if not free(x, y) or (y < -38 and x > 30):
            continue
        if d < 9 and n % 5 < 2:
            fern(x, y, rr.uniform(1.6, 2.5), 1600 + n)
        elif n % 4 == 0:
            tuft(x, y, rr.uniform(0.9, 1.4), 1700 + n, 'kwiat_b' if n % 8 else 'kwiat_z')
        else:
            tuft(x, y, rr.uniform(1.0, 1.7), 1700 + n)
        n += 1
    # reeds by the pool
    for i in range(16):
        a = rr.uniform(-1.9, -0.75) if i % 2 else rr.uniform(2.75, 3.5)
        x, y = POOL[0] + POOL[2] * 0.98 * math.cos(a), POOL[1] + POOL[3] * 0.98 * math.sin(a)
        h = rr.uniform(2.6, 4.2)
        hull('trawa2' if i % 3 else 'trawa3', [(x - 0.14, y, -1.4), (x + 0.14, y, -1.4), (x, y + 0.2, -1.4), (x + rr.uniform(-0.7, 0.7), y + rr.uniform(-0.7, 0.7), h)])
    # moss curtains on the cliffs
    G = 'pnacza'
    for i, (s, z, w, L) in enumerate(((0.07, 24, 5, 6), (0.12, 30, 6, 8), (0.17, 42, 6, 9), (0.215, 28, 5, 8), (0.25, 48, 6, 10), (0.29, 34, 5, 9), (0.405, 50, 6, 11),
                                      (0.44, 32, 5, 9), (0.49, 45, 7, 10), (0.55, 40, 6, 10), (0.60, 47, 6, 9), (0.71, 45, 6, 10), (0.76, 30, 6, 9), (0.80, 40, 5, 10),
                                      (0.86, 26, 6, 8), (0.92, 24, 5, 7))):
        ss = s * TOTAL
        p, n_, _ = at(ss)
        q = p - n_ * (batter(z, ss) - 2.0)
        curtain((q.x, q.y, z), w, L, 1800 + i, rz=math.atan2(n_.x, -n_.y), m='mech2' if i % 2 else 'mech3')


# ---------------------------------------------------------------- render-only context
def ctx_z(x, y):
    """The land round the model as in Data/Terrain/meadows: the ravine's floor in front, the plateau about."""
    pl = 23 + 4 * math.sin(x * 0.021 + 1) + 3 * math.sin(y * 0.027) + (7 if x > 20 else 0) * smooth((x - 20) / 40)
    lo, hi = -52 - 0.10 * (-60 - y), 40 + 0.02 * (-60 - y)
    if y < -30:
        if x > hi:                      # the slope of the hunters' ramp south of the road
            return -0.15 + pl * smooth((y + 125) / 95) * smooth((x - hi) / 22)
        d = max(lo - x, x - hi)
        return -0.15 + (pl + 0.15) * smooth(d / 9)
    return pl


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
    st = 11.0
    N = 34
    V = {}
    for i in range(-N, N + 1):
        for j in range(-N, N + 1):
            sx, sy = i * st * (1 + 0.02 * abs(i)), j * st * (1 + 0.02 * abs(j)) + 0
            V[i, j] = (sx, sy, ctx_z(sx, sy))
    # near the ravine's mouth a finer grid
    def tri(q):
        cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
        s, d = nearest(cx, cy)
        return cx, cy, d
    for i in range(-N, N):
        for j in range(-N, N):
            q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            cx, cy, d = tri(q)
            if -72 < cx < 66 and -128 < cy < 64:
                continue
            steep = max(p[2] for p in q) - min(p[2] for p in q) > 9
            face('c_cliff' if steep else rr.choice(('c_grass', 'c_grass2')), q, (0, 0, 1))
    f = 4.0
    for i in range(int(-88 / f), int(84 / f)):
        for j in range(int(-150 / f), int(82 / f)):
            x, y = i * f, j * f
            s, d = nearest(x + f / 2, y + f / 2)
            if y > -62 and d > -11 and not (y < -34 and x > 24):
                continue
            z = [ctx_z(a, b_) for a, b_ in ((x, y), (x + f, y), (x + f, y + f), (x, y + f))]
            sd = abs(x + f / 2 + 37.5)
            if y < -66 + f and sd < 7:
                z = [min(v, -1.4 if sd < 4.5 else -0.5) for v in z]
            q = [(x, y, z[0]), (x + f, y, z[1]), (x + f, y + f, z[2]), (x, y + f, z[3])]
            steep = max(z) - min(z) > 3.0
            road = abs(x + f / 2 - 4) < 4.2 and y < -62
            face('c_cliff' if steep else ('c_road' if road else rr.choice(('c_grass', 'c_grass2'))), q, (0, 0, 1))
    face('c_woda', [(-42, -64, -0.62), (-33, -64, -0.62), (-32, -150, -0.62), (-44, -150, -0.62)], (0, 0, 1))
    k = 0
    while k < 130:
        a, d = rr.uniform(0, math.tau), rr.uniform(82, 330)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -55 and -62 < x < 52 or (y < -60 and abs(x) < 95 and d < 210):
            continue
        z = ctx_z(x, y)
        h = rr.uniform(16, 28)
        limb('c_trunk', (x, y, z - 1), (x, y, z + h * 0.3), 0.8, 0.6, 5)
        for q in range(3):
            cyl('c_pine' if (k + q) % 2 else 'c_pine2', (x, y, z + h * (0.18 + 0.25 * q)), h * (0.24 - 0.055 * q), h * 0.4, 6, 0.0, (0, 0, rr.uniform(0, 1)))
        k += 1
    for k in range(12):
        x = -1400 + k * 250 + rr.uniform(-60, 60)
        y = 1300 + rr.uniform(-150, 150)
        h = rr.uniform(260, 420)
        r = rr.uniform(200, 280)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 6, 0.0, (0, 0, k * 0.4))
        cyl('c_snow', (x, y, h * 0.72 - 5), r * 0.28 + 2, h * 0.28 + 1, 6, 0.0, (0, 0, k * 0.4))
    for (fx, fy, frz) in ((8.0, -33.0, 0.1),):
        with place((fx, fy, ground_z(fx, fy)), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))
    bear(-5.0, -3.0, 0.9, 1.25)
    bear(13.0, 4.0, -0.7, 1.1, 'c_bear2')
    bear(-12.5, 14.0, -1.4, 1.2)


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
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.5'))
    setup_world()
    for name, e, col, rot in (('sun', 3.0, (1.0, 0.72, 0.50), (56, 0, 12)), ('fill', 1.5, (0.62, 0.70, 1.0), (50, 0, -62))):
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
        ((-38.0, -132.0, 84.0), (-3.0, 6.0, 19.0), 27, 'PERSP'),      # (1) hero 3/4 from the south-west
        ((40.0, -124.0, 50.0), (-7.0, 10.0, 21.0), 27, 'PERSP'),      # (2) from the south-east: the fall and the stream
        ((18.0, -14.0, 9.0), (-13.0, 38.0, 14.0), 19, 'PERSP'),      # (3) the plaza: the lair and the fall
        ((6.0, -66.0, 5.6), (-2.0, 20.0, 19.0), 18, 'PERSP'),         # (4) player eye on the approach road
        ((-4.0, 2.0, 300.0), (-4.0, 2.0001, 0.0), 0, 'ORTHO'),        # (5) top-down check: --shots 5 --out <dir>, not committed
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
            cam.data.ortho_scale = 210.0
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
    cliffs()
    rim()
    lair()
    moss_cave()
    water()
    floor()
    scree()
    trees()
    wood()
    honey_tree()
    small()
    sc = bpy.context.scene
    model = bpy.data.collections.new('niedzwiedzi_jar')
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
    # nothing over the ground on the plaza, on the way in and on the road to the Moss Cave
    for name, pts in (('plaza', [(PLAZA[0] + r * math.cos(a), PLAZA[1] + r * math.sin(a)) for r in (0, 4, 8, 12, 14) for a in [i * math.tau / 24 for i in range(24)]]),
                      ('way in', [(x, y) for y in range(-66, -11, 2) for x in (2, 4.5, 7)]),
                      ('cave road', [(ROAD[i][0] + (ROAD[i + 1][0] - ROAD[i][0]) * t / 6 + o, ROAD[i][1] + (ROAD[i + 1][1] - ROAD[i][1]) * t / 6) for i in range(len(ROAD) - 1) for t in range(7) for o in (-3, 0, 3)])):
        bad = set()
        for x, y in pts:
            hit, loc, _, _, ob, _ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, 9.0)), Vector((0, 0, -1)))
            if hit and abs(loc.z) > 0.35:      # (past y -62 the terrain's road)
                bad.add((round(x), round(y), ob.name if ob else None, round(loc.z, 1)))
        print('OPEN', name, 'ok' if not bad else sorted(bad)[:12])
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
        render_all()


main()
