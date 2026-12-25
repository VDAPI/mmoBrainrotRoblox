"""Ice Grotto (frostpeak_grotto), team models v01: python3 build.py [--seen view.json] [name,name]
--seen drops the faces no player sees where the model stands (seen.py): first build whole, place.py, then build with it.
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor. One mesh per colour: <glb>_<part>__<Roblox material>.
The helpers (add .. spline, export) come from ../nora/build.py. `icicles_*`: origin = the ceiling. `ropes`: made for the
Chimney (rot 0, at the shaft's middle). Ice is opaque: a deep body, a bright skin on its edges, Neon only in the depth."""
import json, math, os, random, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from field import Field
import seen
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'abyss': ('#0E2A45', 'Ice'), 'ice_d': ('#1D4C70', 'Ice'), 'ice': ('#2C6F90', 'Ice'), 'ice_l': ('#76B4CE', 'Ice'),
    'glow': ('#19AFC6', 'Neon', 1.15), 'glow_h': ('#4FE0E6', 'Neon', 1.25), 'glow_m': ('#1A8CA6', 'Neon', 1.0), 'glow_d': ('#125F80', 'Neon', .8), 'shade': ('#0B2638', 'SmoothPlastic'), 'glow_n': ('#0E3D5C', 'Neon', .8), 'mam': ('#5A3B26', 'Fabric'), 'mam_d': ('#33221B', 'Fabric'), 'mam_l': ('#7E5533', 'Fabric'), 'mam_h': ('#A67A4C', 'Fabric'), 'deep': ('#163753', 'Ice'), 'pane': ('#6FB2CC', 'Glass', 0, .07), 'cloak': ('#394059', 'Fabric'), 'cloak_l': ('#A08D74', 'Fabric'),
    'snow': ('#9AAFC7', 'Snow'), 'way': ('#5C738F', 'Snow'), 'print_d': ('#33465F', 'Snow'), 'print': ('#4C6480', 'Snow'), 'bark': ('#5E483A', 'Wood'), 'bark_l': ('#94764F', 'Wood'), 'rock': ('#343D52', 'Slate'), 'rock_d': ('#1D2433', 'Basalt'),
    'bone': ('#D6CDB6', 'SmoothPlastic'), 'tusk': ('#E3D3AE', 'SmoothPlastic'), 'tusk_d': ('#A88C62', 'SmoothPlastic'), 'hole': ('#0C1119', 'SmoothPlastic'),
    'fur': ('#6E5644', 'Fabric'), 'fur_d': ('#453630', 'Fabric'), 'fur_l': ('#C9BFB0', 'Fabric'), 'fur_g': ('#727A88', 'Fabric'),
    'wood': ('#6A4E36', 'Wood'), 'wood_d': ('#40312A', 'Wood'), 'rope': ('#A58B60', 'Fabric'), 'canvas': ('#B9652E', 'Fabric'), 'canvas_d': ('#7C4326', 'Fabric'),
    'iron': ('#4A4E58', 'Metal'), 'gold': ('#C8963C', 'Metal'), 'lamp': ('#FFB35C', 'Neon', 1.9), 'fire': ('#FF8A32', 'Neon', 1.5),
    'fish': ('#7E94A0', 'SmoothPlastic'), 'fish_d': ('#0F3048', 'SmoothPlastic'), 'feather': ('#565D78', 'Fabric'), 'feather_l': ('#C6C4CC', 'Fabric'), 'egg': ('#CFE3DC', 'SmoothPlastic'),
    'sky': ('#A9CDEC', 'Neon', .9), 'sky_d': ('#5C8DBD', 'Neon', .8), 'water': ('#0E4257', 'Glass'),
}
G = {}
DRIFT = [0]  # 1: snow has drifted over the foot of the model
NR = {}  # the smooth normals of the bodies made in a Field: colour -> {vertex: normal}
NOW = ['']
MERGE = {  # close colours share one mesh: model -> {colour: the colour it is drawn with}
    'icicles_01': {'abyss': 'ice_d'}, 'icicles_02': {'abyss': 'ice_d'}, 'column': {'snow': 'ice_l', 'abyss': 'ice_d'}, 'curtain_01': {'snow': 'ice_l', 'abyss': 'ice_d'}, 'curtain_02': {'snow': 'ice_l', 'abyss': 'ice_d'},
    'serac_01': {'abyss': 'ice_d', 'ice_l': 'ice'}, 'serac_02': {'abyss': 'ice_d', 'ice_l': 'ice'}, 'hump': {'abyss': 'ice_d', 'ice_l': 'ice'}, 'shards': {'abyss': 'ice_d', 'ice_l': 'ice_d', 'ice': 'ice_d'}, 'ground_lake': {'ice_d': 'ice'}, 'ground_brook': {'ice_d': 'ice'}, 'ground_pond': {'ice_d': 'ice'},
    'bankdrift': {'ice_d': 'snow', 'ice': 'snow', 'ice_l': 'snow', 'abyss': 'snow'}, 'stone': {'ice': 'snow', 'ice_l': 'snow', 'ice_d': 'snow', 'abyss': 'rock_d'}, 'door': {'abyss': 'ice_d'}, 'fangs': {}, 'arch': {},
    'camp': {'wood_d': 'wood', 'fur_d': 'fur', 'rope': 'fur_l', 'rock': 'iron', 'lamp': 'fire', 'canvas_d': 'canvas'},
    'icehole': {'wood_d': 'wood', 'crate': 'wood', 'rope': 'fur', 'fur_l': 'fur', 'fish_d': 'iron', 'ice_d': 'ice'}, 'needles': {'wood_d': 'wood', 'egg': 'feather_l', 'iron': 'rock_d', 'ice': 'ice_l', 'ice_d': 'ice_l', 'abyss': 'rock_d'},
    'crag': {'wood_d': 'wood', 'egg': 'feather_l', 'ice': 'ice_l', 'ice_d': 'ice_l', 'abyss': 'rock_d', 'feather': 'rock_d'}, 'bivouac': {'wood_d': 'wood', 'fur': 'canvas_d', 'fur_l': 'rope', 'iron': 'rock_d', 'ice': 'ice_l', 'ice_d': 'ice_l', 'abyss': 'rock_d'},
    'throne': {'abyss': 'ice_d', 'glow_m': 'glow', 'glow_d': 'glow'}, 'mammoth': {'iron': 'hole', 'wood': 'mam_l'}, 'burrow_02': {'abyss': 'hole', 'fur_d': 'fur', 'fur_g': 'fur', 'ice': 'ice_l', 'ice_d': 'rock_d'}, 'rift': {'ice_l': 'ice', 'ice_d': 'ice', 'abyss': 'rock_d'}, 'shaft': {}, 'bones': {'hole': 'tusk_d'}, 'furbed': {'fur_d': 'fur'}, 'boatden': {'glow': 'glow_m', 'glow_h': 'glow_m', 'glow_d': 'glow_m', 'abyss': 'ice_d', 'iron': 'wood_d', 'rope': 'fur_l'}, 'roost': {'wood': 'bark_l', 'wood_d': 'bark', 'egg': 'feather_l', 'feather': 'rock_d', 'iron': 'rock_d', 'rope': 'canvas', 'ice': 'ice_l', 'ice_d': 'ice_l', 'abyss': 'rock_d'},
    'packden': {'glow_m': 'glow', 'glow_d': 'glow', 'iron': 'hole'},
}


def add(m, vs, fs, smooth=False, M=None):
    m = MERGE.get(NOW[0], {}).get(m, m)
    V, F = G.setdefault(m, ([], []))
    o = len(V)
    V.extend((M @ Vector(v) if M else Vector(v)) for v in vs)
    F.extend((tuple(i + o for i in f), smooth) for f in fs)


def at(x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X') \
        @ Matrix.Rotation(math.radians(ry), 4, 'Y')
    return M @ (Matrix.Diagonal((*s, 1)) if isinstance(s, tuple) else Matrix.Scale(s, 4))


def hull(m, pts, M=None):
    b = bmesh.new()
    for p in pts:
        b.verts.new(p)
    r = bmesh.ops.convex_hull(b, input=b.verts)
    bmesh.ops.delete(b, geom=list(set(r['geom_interior'] + r['geom_unused'])), context='VERTS')
    b.verts.index_update()
    add(m, [v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces], False, M)
    b.free()
def rock(m, c, s, seed, n=13, moss=None, M=None):
    r = random.Random(seed); pts = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n; a = i * 2.4 + r.uniform(-.4, .4); q = math.sqrt(1 - z * z); k = r.uniform(.8, 1.12)
        pts.append((c[0] + q * math.cos(a) * s[0] * k, c[1] + q * math.sin(a) * s[1] * k, c[2] + z * s[2] * k))
    hull(m, pts, M)
    if moss:  # a cushion on the top
        hull(moss, [(c[0] + math.cos(a) * s[0] * r.uniform(.45, .7), c[1] + math.sin(a) * s[1] * r.uniform(.45, .7), c[2] + s[2] * h)
                    for a in [k * pi / 3.5 for k in range(7)] for h in (.62, .9)] + [(c[0], c[1], c[2] + s[2] * 1.12)], M)


def box(m, c, s, M=None, rot=(0, 0, 0)):
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1])
    q = M @ q if M else q
    x, y, z = (v / 2 for v in s)
    add(m, [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)],
        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], False, q)


def tube(m, path, rad, n=6, smooth=True, M=None, caps=True):
    """swept tube; rad = number or list"""
    P = [Vector(p) for p in path]; k = len(P)
    rad = rad if isinstance(rad, (list, tuple)) else [rad] * k
    vs, fs = [], []
    up = None
    for i, p in enumerate(P):
        t = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized()
        if up is None:
            up = t.orthogonal().normalized()
        u = (up - t * up.dot(t)); u = u.normalized() if u.length > 1e-4 else t.orthogonal().normalized(); up = u
        w = t.cross(u)
        for j in range(n):
            a = 2 * pi * j / n
            vs.append(p + (u * math.cos(a) + w * math.sin(a)) * rad[i])
    for i in range(k - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            fs.append((a, b, b + n, a + n))
    if caps:
        fs += [tuple(reversed(range(n))), tuple(range((k - 1) * n, k * n))]
    add(m, vs, fs, smooth, M)


def lathe(m, prof, n=12, M=None, smooth=True, wob=0, seed=0):
    """profile [(r, z)] round Z"""
    r = random.Random(seed); ph = r.uniform(0, 6); vs, fs = [], []
    for (rr, z) in prof:
        for j in range(n):
            a = 2 * pi * j / n; k = 1 + wob * (math.sin(3 * a + ph) + .6 * math.sin(5 * a + ph * 2))
            vs.append((math.cos(a) * rr * k, math.sin(a) * rr * k, z))
    for i in range(len(prof) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            fs.append((a, b, b + n, a + n))
    add(m, vs, fs, smooth, M)


def ball(m, c, s, n=8, k=5, M=None, smooth=True, rz=0, rx=0):
    q = at(*c, rz=rz, rx=rx, s=s if isinstance(s, tuple) else (s, s, s))
    lathe(m, [(math.cos(a), math.sin(a)) for a in [-pi / 2 * .98 + pi * .98 * i / k for i in range(k + 1)]], n, M @ q if M else q, smooth)


def cyl(m, c, r, h, n=10, r2=None, M=None, rot=(0, 0, 0), smooth=False):
    q = at(*c, rz=rot[2], rx=rot[0], ry=rot[1]); q = M @ q if M else q
    r2 = r if r2 is None else r2
    vs = [(math.cos(2 * pi * j / n) * rr, math.sin(2 * pi * j / n) * rr, z) for rr, z in ((r, 0), (r2, h)) for j in range(n)]
    add(m, vs, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [tuple(reversed(range(n))), tuple(range(n, 2 * n))], smooth, q)


def sheet(m, P, nu, nv, both=True, smooth=True, M=None, off=0.06):
    vs = [Vector(P(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    add(m, vs, fs, smooth, M)
    if both:
        nrm = (vs[1] - vs[0]).cross(vs[nu + 1] - vs[0]); nrm = nrm.normalized() * off if nrm.length > 1e-6 else Vector((0, off, 0))
        add(m, [v - nrm for v in vs], [tuple(reversed(f)) for f in fs], smooth, M)


def bones_(c, n, seed, r=2.5, M=None):
    q = random.Random(seed)
    for _ in range(n):
        a, d, t = q.uniform(0, 6.3), q.uniform(0, r), q.uniform(0, 6.3); L = q.uniform(.7, 1.5)
        x, y = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d
        tube('bone', [(x - math.cos(t) * L, y - math.sin(t) * L, c[2] + .16), (x + math.cos(t) * L, y + math.sin(t) * L, c[2] + .2)], .15, 4, M=M)


def spline(P, k=4):
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for j in range(k):
            t = j / k
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


# ---------------------------------------------------------------------------------------------------------------- ice
def cut(pts, M=None, body='ice_d', edge='ice_l', w=.22, snow=None):
    """a block of ice: the convex hull of pts with bright chamfers; `snow` = snow lies on its faces that look up"""
    b = bmesh.new()
    for p in pts:
        b.verts.new(p)
    r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=list(set(r['geom_interior'] + r['geom_unused'])), context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=.12, verts=b.verts, edges=b.edges)
    old = [(f.normal.copy(), f.calc_center_median()) for f in b.faces]
    bmesh.ops.bevel(b, geom=list(b.edges), offset=w, segments=1, affect='EDGES', profile=.5, clamp_overlap=True)
    b.normal_update(); b.verts.index_update(); A = {}
    for f in b.faces:
        own = any(f.normal.dot(n) > .9995 and abs((f.calc_center_median() - c).dot(n)) < .02 for n, c in old)
        k = f.normal.z * .75 - f.normal.x * .45 - f.normal.y * .25
        A.setdefault((snow if snow and f.normal.z > .72 else (('ice' if k > .42 else 'abyss' if k < -.28 else 'ice_d') if body == 'facet' else body)) if own else edge if f.normal.z > .3 or body != 'facet' else 'ice', []).append([v.index for v in f.verts])
    V = [v.co.copy() for v in b.verts]
    for m, F in A.items():
        use = sorted({i for f in F for i in f}); n = {v: i for i, v in enumerate(use)}; add(m, [V[i] for i in use], [[n[i] for i in f] for f in F], False, M)
    b.free()


def icicle(p, L, r, m='ice', n=5, bend=(0, 0), tip=None):
    """hangs from p (its root goes 1.2 r up into what holds it), swollen rings, a sharp tip (in the colour `tip`)"""
    x, y, z = p; ph = (x * 7 + y * 3) % 6; vs = []; T = ((-1.2 * r / L, 1.3), (.06, 1.0), (.3, .7), (.62, .4), (1, .0)); q = random.Random(int(x * 91 + z * 17)); w = [q.uniform(.85, 1.15) for _ in T]
    for (t, k), f in zip(T[:-1], w):
        vs += [(x + bend[0] * t * t + math.cos(ph + 2 * pi * j / n) * r * k * f, y + bend[1] * t * t + math.sin(ph + 2 * pi * j / n) * r * k * f, z - t * L) for j in range(n)]
    vs.append((x + bend[0], y + bend[1], z - L)); k = len(T) - 1; F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k - 1) for j in range(n)] + [((k - 1) * n + j, k * n, (k - 1) * n + (j + 1) % n) for j in range(n)]
    c = 2 * n if tip else len(F); add(m, vs, F[:c], True)
    if tip:
        o = 2 * n; add(tip, vs[o:], [tuple(i - o for i in f) for f in F[c:]], True)


def fall_great():
    """the middle one, 54 wide and 48 high: two broad steps, the upper sheet breaks over a ledge into deep icicles"""
    q = random.Random(3); F = Field((-31, -16, -4), (31, 6, 49), .5, 3)
    F.hull('ice', [(x, y, z) for x, z in ((-21, -6), (25, -6), (-24, 20), (25, 22), (-17, 52), (18, 52)) for y in (-.6, 7)], 1, .5, warp=1.1, size=9)
    F.hull('ice', [(x, y, z) for x, z in ((-27, -6), (28, -6), (-23, 23), (24, 24)) for y in (-3.6 if z < 0 else -1.6, 7)], 2, .5, warp=1.2, size=8)
    for i in range(9):  # the upper sheet
        x = -17 + i * 4.3 + q.uniform(-.9, .9); r = q.uniform(1.5, 2.9); F.tube('ice', [(x * .86, 1, 51), (x * .92, -.6, 44), (x + q.uniform(-.8, .8), -1.6 - r * .3, 35), (x * 1.04, -3.4, 27)], [r * .8, r, r * .8, r * 1.15], 1.0, warp=.4, size=6)
    for x, z, w, d in ((-19, 28.5, 5.6, 4), (-9.6, 24.4, 6, 5), (.6, 21.4, 5.4, 4.8), (11.4, 25.4, 6.4, 5), (21.6, 30, 4.4, 3.4)):  # the ledge
        lip(F, x, -3.6, z, w, d, q, int(w * 1.05), 11)
    for x, r, x1 in ((-21, 3.0, -24), (-14, 3.6, -15.6), (-6.4, 2.7, -6), (-.2, 3.6, .6), (7.4, 2.6, 7), (13, 2.4, 13.4), (19.4, 3.5, 21), (25, 2.2, 27)):  # the lower streams
        F.tube('ice', [(x, -2, 26), (x * 1.02, -3.4, 18), (x1 + q.uniform(-.8, .8), -4.8, 9), (x1, -6.4, 2), (x1 * 1.05, -8.6, -5)], [r * .95, r * 1.05, r * 1.15, r * 1.4, r * 2], 1.6)
    lip(F, -10, -6.4, 9.6, 5.4, 3, q, 5, 6); lip(F, 13, -6.8, 7.2, 5, 3, q, 4, 5)
    for x, y, r, h in ((-19, -9, 6, 2.2), (-6, -10.5, 7, 1.6), (8, -10, 6, 2.4), (21, -9.5, 6.4, 1.8)):
        F.ball('ice', (x, y, -1), (r, r * .62, h + 1), 1.6)
    for x, y, r, h in ((-26, -5, 2.4, 7), (27, -5.4, 2.8, 5), (-1, -12.4, 1.2, 1.8), (15.4, -12.6, 1.5, 2.6)):
        block(F, (x, y, 0), r, h, (q.uniform(-.8, .8), -.4), int(300 + x), m='ice')
    fy = lambda x, z: -1.9 if z > 27 else -5.6
    for x, z0, z1, w, b in ((-12.6, 28, 43, .95, .5), (2.4, 29.5, 46, 1.25, -.7), (12.8, 27, 38, .7, .5), (-17.6, 3, 17, .9, -.5), (-8.4, 2, 16.5, 1.3, .7), (6.2, 2.5, 20, 1.45, .6), (13.4, 1.5, 15, .8, -.4), (21.4, 3, 18, .8, .5)):
        cleft(F, x, fy, z0, z1, w, 3.4, b, int(x * 7))
    F.flute(.42, 2.6); body(F, 3700, lambda x, y, z: (y < 2.4) & (z > -3) & (z < 48))


def fall_left():
    """the left one, 26 wide: narrow and tall, one long braid that narrows in its waist"""
    q = random.Random(11); F = Field((-18, -13, -4), (18, 6, 47), .45, 11)
    F.hull('ice', [(x, y, z) for x, z in ((-11, -6), (12, -6), (-6.4, 22), (7, 22), (-10, 50), (9, 50)) for y in (-.4, 7)], 1, .5, warp=.9, size=7)
    for i, (x0, x1, x2, r) in enumerate(((-8, -3.6, -9.4, 1.9), (-4.6, 1.6, -4, 2.3), (-.4, -1.6, .6, 2.5), (3.4, 3.6, 5.4, 1.8), (7.2, 1.2, 9.4, 2.2))):
        F.tube('ice', [(x0, 1, 49), (x0 * .9, -.8, 41), ((x0 + x1) / 2, -2.2, 31), (x1, -3 - i % 2, 21), ((x1 + x2) / 2, -3.6, 11), (x2, -5.2, 3), (x2 * 1.15, -7.4, -5)], [r * v for v in (.95, 1.05, .95, .9, 1.05, 1.35, 1.9)], 1.2)
    lip(F, -5.6, -1.6, 37, 5.2, 3, q, 6, 12); lip(F, 6.2, -2.2, 29.6, 4, 2.6, q, 4, 7.5); lip(F, -6, -4.4, 14, 3.4, 2.4, q, 3, 5)
    for x, y, r, h in ((-6, -8, 5.6, 2), (6.6, -7.4, 5, 1.6)):
        F.ball('ice', (x, y, -1), (r, r * .62, h + 1), 1.5)
    block(F, (-14, -3.4, 0), 2.5, 9, (-.8, -.4), 81); block(F, (14, -3, 0), 2.1, 5, (.6, -.5), 82)
    for x, z0, z1, w, b in ((1.4, 24.5, 45, 1.1, .7), (-2.2, 3, 19, 1.15, -.8), (6.4, 5, 21, .75, .6), (-3.8, 27, 36, .5, .4)):
        cleft(F, x, lambda x, z: -1.9 if z > 26 else -4.4, z0, z1, w, 3.2, b, int(x * 7 + 3))
    F.flute(.38, 2.4); body(F, 2550, lambda x, y, z: (y < 2.4) & (z > -3) & (z < 46))


def fall_right():
    """the right one, 28 wide: torn, half of it broke off; a hanging tongue of long icicles over a heap of its blocks"""
    q = random.Random(23); F = Field((-19, -14, -4), (19, 6, 45), .45, 23)
    F.hull('ice', [(x, y, z) for x, z in ((1, -6), (13, -6), (-1, 16), (13.6, 18), (-13, 27), (-11, 48), (12, 48)) for y in (-.4, 7)], 1, .5, warp=1.0, size=7)
    for x, r in ((4.2, 2.0), (8, 2.7), (12, 2.0)):  # what stands to the ground
        F.tube('ice', [(x * .8, 1, 47), (x * .9, -1.2, 36), (x, -2.8, 24), (x + .4, -3.6, 12), (x + .8, -5.6, 3), (x * 1.2, -7.6, -5)], [r * v for v in (.9, 1, .85, 1, 1.3, 1.9)], .9, warp=.45, size=5)
    for x, r in ((-10, 2.0), (-6, 2.5), (-1.8, 1.8)):
        F.tube('ice', [(x * .9, 1, 47), (x, -1.4, 37), (x + .4, -2.4, 28)], [r, r, r * 1.1], .9, warp=.4, size=5)
    lip(F, -8.4, -2.4, 28, 5.6, 3.2, q, 7, 14, r=(.5, 1.5)); lip(F, -1, -2.6, 24, 3.6, 2.8, q, 4, 10); lip(F, 9.6, -4, 19.4, 4, 2.6, q, 4, 6)
    for x, y, r, h, l in ((-11, -3, 3.4, 9, -1), (-5, -5.4, 2.9, 5.4, .8), (-14.6, -5.4, 2, 4, -.6), (-8, -8.4, 1.7, 2.6, .4), (-1.4, -8, 1.5, 2.2, -.5), (-6.6, -1, 3, 8.6, .6)):
        block(F, (x, y, 0), r, h, (l, -.5), int(700 + x * 3), n=6)
    for x, z0, z1, w, b in ((5.8, 4, 17, 1.0, .5), (-3.6, 30, 44, 1.0, .6), (6, 22.5, 41, .9, -.6), (10.6, 2, 12, .7, .4)):
        cleft(F, x, lambda x, z: -2 if z > 24 else -4.4, z0, z1, w, 3.2, b, int(x * 7 + 5))
    F.put(lambda x, y, z: np.sqrt(((x + 6.5) / 5.6) ** 2 + ((y - 1.4) / 3) ** 2 + ((z - 15) / 8) ** 2) * 3 - 3, (-12.1, -1.6, 7), (-.9, 4.4, 23), 'glow', .8, cut=True)
    F.flute(.38, 2.4); body(F, 2450, lambda x, y, z: (y < 5) & (z > -3) & (z < 44))


def arch():
    """a bridge of ice over the hall: 122 between its feet, its crown 37 high; flowstone and icicles under it, snow on its back"""
    q = random.Random(8); F = Field((-74, -11, -6), (74, 11, 48), .8, 8); N = 18; P, R = [], []
    for i in range(N + 1):
        t = pi * i / N; c, s = math.cos(t), max(0, math.sin(t)); P.append((-61 * math.copysign(abs(c) ** .8, c) + 1.2 * math.sin(i * 1.7), 3 * math.sin(t * 2) + math.sin(i * 2.3), -6 + 45 * s ** .72 + 1.2 * math.sin(i * 1.1 + 1) * s)); R.append((3.0 + 4.3 * abs(c) ** 1.9) * q.uniform(.86, 1.16))
    F.tube('ice', P, R, 1, warp=1.0, size=8)
    for i in range(3, N - 2):  # rolls of flowstone under it, icicles out of them, drifts on its back
        x, y, z = P[i]; r = R[i]
        if q.random() < .75:
            lip(F, x + q.uniform(-2, 2), y - r * .3, z - r * .75, q.uniform(2.6, 4.6), r * .7, q, q.choice((1, 2, 3, 4)), q.uniform(5, 10), r=(.55, 1.1))
        F.ball('snow', (x + q.uniform(-1, 1), y - .3, z + r * .86), (q.uniform(3, 5.4), r * .74, 1.1), 1.0)
    for s in (-1, 1):
        for x, y, r, r2 in ((54, -5, 1.7, 2.6), (57, -7, 2.2, 3.4), (61, -7.4, 2, 4), (57, 6, 2.2, 3.6)):  # old drips down its feet
            j = 2 if s < 0 else N - 2; F.tube('ice', [(s * (x - 5), y * .3, 22), (s * (x - 1.6), y * .72, 13), (s * x, y * .9, 5), (s * (x + 1), y * 1.15, -7)], [r * .5, r * .8, r, r2], 1.6)
        block(F, (s * 67, -3, 0), 3, 9, (s * 1, -.4), 90 + s, z0=-6); drift(F, s * 62, -8.4, 7, 2)
    body(F, 2450, lambda x, y, z: z > -4)


def icicles(v):
    """a stalactite of the ceiling itself (z = 0 is the rock over its middle): lobed roots of dark ice spread along the vault like the foot of a tree
    and run together into a boss, only the points hanging from it are bright"""
    q = random.Random(40 + v); W, n, L = ((8.4, 13, 17), (5.6, 8, 13))[v]; E = W * 2.5; F = Field((-E, -E, -L * 1.15 - 3), (E, E, 8), .5, v + 4); p1, p2 = q.uniform(0, 6), q.uniform(0, 6)

    def root(x, y, z):
        t = np.clip((z + 4.6) / 7.6, 0, 1.3); a = np.arctan2(y, x); k = 1 + t * (.24 * np.sin(3 * a + p1) + .15 * np.sin(5 * a + p2)); r = np.sqrt((x * .92) ** 2 + (y * 1.12) ** 2)
        return np.maximum((r - W * (.5 + 1.35 * t ** 2.3) * k) * .62, -4.8 - z)
    F.put(root, (-E, -E, -5), (E, E, 8), 'ice', 1.2, warp=.8, size=6); F.ball('ice', (W * .4, W * .15, -1.8), (W * .5, W * .45, 4), 1.8); F.ball('ice', (-W * .42, -W * .2, -1.2), (W * .42, W * .42, 3.2), 1.8)
    for k in range(n):
        a = k * 2.4; d = W * .82 * math.sqrt((k + .3) / n); l = L * (1 - (d / W) ** 1.2 * .7) * q.uniform(.4, 1.1); d *= .62; x, y = math.cos(a) * d, math.sin(a) * d * .85; p = (x, y, min(z for z, v in zip(F.ax[2], F.D[int((x - F.lo[0]) / F.h), int((y - F.lo[1]) / F.h)]) if v < 0) + 1.3); r = .5 + l * .085; F.tube('ice', [p, (p[0], p[1], p[2] - 2 - l * .15)], [r * 1.6, r * .85], 1.3); F.hang.append((p, l + 2, r, (q.uniform(-.3, .3), q.uniform(-.3, .3))))

    def tone(T, c, nn, op, th, near):
        o = ice_tone(T, c, nn, op, th, near); o[(c[:, 2] > -2.2 + .8 * np.sin(c[:, 0] * .9 + p1)) | (o == 'ice_l')] = 'ice_d'; return o
    body(F, (300, 205)[v], lambda x, y, z: z < 6.4, tone)


def column():
    """a pillar grown together of ice that dripped for a thousand years: 40 high (scaled to the ceiling)"""
    q = random.Random(5); F = Field((-10, -10, -5), (10, 10, 42), .5, 5)
    F.tube('ice', [(0, 0, -5), (.4, 0, 3), (-.5, 0, 11), (.5, .3, 21), (0, 0, 30), (.3, 0, 36), (0, 0, 43)], [6, 4.4, 3.0, 2.2, 2.8, 4.4, 7.4], 1, warp=.6, size=5)
    for k in range(7):
        a = 2 * pi * k / 7 + q.uniform(-.3, .3); e = lambda r: (math.cos(a + r * .03) * r, math.sin(a + r * .03) * r); w = q.uniform(.7, 1.5)
        F.tube('ice', [(*e(7), 41), (*e(4.6), 35), (*e(2.9), 27), (*e(2.3), 19), (*e(3.1), 10), (*e(4.8), 3), (*e(6.8), -4)], [w * v for v in (1.5, 1.2, .9, .8, 1, 1.4, 1.9)], .6)
    lip(F, -3.4, -2.8, 33.4, 3.6, 2.8, q, 4, 9); lip(F, 4, -2, 35, 3.4, 3, q, 4, 7); lip(F, .6, -2.6, 22.6, 2.8, 2, q, 2, 5); drift(F, -2, -5, 5, 1.5)
    body(F, 800, lambda x, y, z: (z > -4) & (z < 41) & (y < 6))


def curtain(v=1):
    """a small frozen fall on a plain wall (scaled to the ceiling), no light in it. 1: 26 wide, 34 high, one closed sheet of ribs, a sill across it
    with a fringe of icicles; 2: a fall that came down in three steps, high on the left, each step a sill of its own"""
    q = random.Random(44 + v); F = Field((-17, -10, -4), (17, 5, 37), .5, 44 + v)
    if v == 1:
        F.hull('ice', [(x, y, z) for x, z in ((-11, -5), (12, -5), (-9, 18), (10, 20), (-7, 39), (9, 39)) for y in (-1.8, 6)], 1, .6, warp=.8, size=6)
        for x, r, zt in ((-9.4, 1.6, 33), (-5.4, 2.5, 39), (-1, 1.9, 39), (3.4, 2.7, 39), (8.2, 2.0, 36)):
            F.tube('ice', [(x * .8, 1.6, zt), (x * .86, -1.6, zt - 7), (x * .95 + q.uniform(-.6, .6), -2.4, zt * .5), (x * 1.04, -3.6, 6), (x * 1.16, -5.4, -4)], [r, r, r * .95, r * 1.25, r * 2], 1.3, warp=.4, size=5)
        lip(F, -5.4, -3.6, 27, 4.6, 3, q, 5, 12); lip(F, 4.8, -4.2, 13.6, 6.4, 3, q, 6, 7); drift(F, 0, -5.4, 12, 1.8)
    else:
        for x0, x1, h, y in ((-13, -3.4, 38, -2.2), (-5, 4.4, 24.5, -3.6), (2.4, 12.4, 13, -5.2)):
            F.hull('ice', [(x, b, z) for x, z in ((x0 - 1, -5), (x1 + 1, -5), (x0 + .6, h), (x1 - .4, h - 1.6)) for b in (y, 6)], .8, .5, warp=.8, size=5)
        for x, r, zt, y in ((-11, 1.5, 38, -1.6), (-6.8, 2.1, 38, -1.8), (-2, 1.6, 23.6, -2.8), (2, 2.0, 23.6, -2.8), (6, 1.7, 12, -3.4), (10, 1.9, 11, -3.2)):
            F.tube('ice', [(x, y + 1, zt), (x, y - .8, zt * .7), (x + q.uniform(-.5, .5), y - 1, zt * .3), (x * 1.06, y - 2.4, -4)], [r, r, r * 1.2, r * 1.9], 1.9, warp=.35, size=5)
        lip(F, -.4, -4, 23, 4.8, 2.6, q, 5, 9); lip(F, 7.4, -4.8, 11.6, 4.8, 2.6, q, 5, 6); F.snow((.2, -1, 25), (5, 4, 2.4), .9); F.snow((8, -1.4, 13.4), (5, 4.4, 2.4), .9); drift(F, -8, -5, 6, 2.6); drift(F, 7, -6, 7, 1.4)
    F.flute(.3, 2.2); body(F, (620, 640)[v - 1], lambda x, y, z: (y < 3.4) & (z > -3) & (z < 36))


def serac(v):
    """the glacier broken into a few big standing blocks: worn edges, snow on their heads, their feet drifted over"""
    F = Field((-18, -9, -5), (18, 9, 30), .5, v); B = ([((-8, 1, 0), 4.6, 13, (-1.6, 0)), ((-.4, 2.6, 0), 5.6, 24, (.8, 1)), ((8.6, 1.4, 0), 4.6, 16, (1.8, .4)), ((3, -4, 0), 2.6, 5, (.6, -.6))],
        [((-7, 2, 0), 5.0, 10, (-1.8, .4)), ((3.4, 2.4, 0), 5.2, 19, (2.2, .8)), ((-1.6, -3.6, 0), 2.6, 5.4, (-.8, -.6)), ((11, .6, 0), 3.4, 7, (1.6, -.4))])[v - 1]
    for k, (c, r, h, l) in enumerate(B):
        block(F, c, r, h, l, v * 100 + k, n=5 + k % 2, z0=-6, soft=.4)
    F.tube('ice', [((-3.6, -2.4, 3), (-1, -1.8, 4))[v - 1], ((-2.8, -3, 13), (.4, -2.6, 12))[v - 1]], [.1, .4], .3, flat=3, cut=True)
    drift(F, -7, -4, 7, 2.2); drift(F, 7, -4.4, 8, 2.6); drift(F, -1, -5.6, 5, 1.2)
    body(F, 700, lambda x, y, z: (z > -3) & (y < 5.5), flat=True)


def floe(v):
    """lies flat on the lake: a window into the deep ice, bright cracks of different width; v 1: a giant fish under it"""
    q = random.Random(70 + v); R = (15, 11, 7)[v]; n = 24; P = []; f0 = q.uniform(0, 6)
    for k in range(n):
        a = 2 * pi * k / n; r = R * (.86 + .16 * math.sin(2 * a + f0) + .1 * math.sin(5 * a + f0 * 2) + q.uniform(-.05, .05)); P.append((math.cos(a) * r * 1.25, math.sin(a) * r * .85))
    add('ice_d', [(x, y, .05) for x, y in P], [tuple(range(n))]); add('abyss', [(x * .62 + .6, y * .58, .08) for x, y in P], [tuple(range(n))])
    if v == 1:  # the shadow of an old pike in the depth
        O = [(8, 0), (7.4, .55), (5.6, 1.0), (3, 1.3), (0, 1.35), (-2.6, 1.05), (-3.4, 1.9), (-4.6, 1.75), (-5, .7), (-6.4, .5), (-8.6, 1.9), (-8, .1), (-8.7, -1.7), (-6.4, -.4), (-4, -.75), (-4.8, -1.9), (-3.2, -1.6), (-2, -1.15), (1.6, -1.3), (2.2, -2.3), (3.4, -1.25), (5.6, -.9), (7.4, -.4)]
        O = [Vector((x * 1.05, y * 1.15 + .03 * x * x - 1, .1)) for x, y in O]; add('shade', O, [t for t in tessellate_polygon([O])])
    for k in range((5, 5, 3)[v]):  # cracks: from a rim into the middle, forked, thin to nothing
        a = 2 * pi * k / 5 + q.uniform(-.4, .4); p = Vector((math.cos(a) * R * .95, math.sin(a) * R * .66)); d = -p.normalized(); w = q.uniform(.08, .2)
        for j in range(q.choice((4, 5, 6))):
            g = q.uniform(-.38, .38); e = Vector((d.x * math.cos(g) - d.y * math.sin(g), d.x * math.sin(g) + d.y * math.cos(g))); z = p + e * q.uniform(1.6, 3.6); s = Vector((-e.y, e.x)); w2 = w * q.uniform(.45, .85)
            add('ice', [(*(p - s * w), .12), (*(p + s * w), .12), (*(z + s * w2), .12), (*(z - s * w2), .12)], [(0, 3, 2, 1)])
            if j == 1:
                f = p + (e + s * q.choice((-1, 1))).normalized() * q.uniform(2, 4); add('ice', [(*(p - s * w * .5), .12), (*(p + s * w * .5), .12), (*f, .12)], [(0, 1, 2), (2, 1, 0)])
            p, w = z, w2


def bankdrift():
    """a long low snow drift at the foot of a plain wall, 26 wide"""
    F = Field((-16, -8, -2), (16, 6, 6), .55, 3)
    for x, y, r, h in ((-7, 1, 7, 2.4), (2, 1.6, 8, 3.4), (9.4, .8, 6, 1.8), (-1, -2.6, 6, .9)):
        drift(F, x, y, r, h, k=2)
    body(F, 110, lambda x, y, z: (z > -1) & (y < 4))


def shards():
    q = random.Random(12); F = Field((-9, -7, -2), (9, 7, 5), .3, 12)
    for k in range(5):
        a, d = k * 2.4, 1 + 2.6 * math.sqrt(k); block(F, (math.cos(a) * d * 1.3, math.sin(a) * d * .8, 0), q.uniform(.7, 1.6), q.uniform(.5, 2.4), (q.uniform(-.7, .7), q.uniform(-.5, .5)), 300 + k, z0=-1.6, cap=k % 2 == 0)
        drift(F, math.cos(a) * d * 1.3 + .6, math.sin(a) * d * .8 - .6, 2, .35)
    body(F, 170, lambda x, y, z: z > -.7, flat=True)


# -------------------------------------------------------------------------------------------------- furs, wood, lights
def tuft(m, p, d, L, w, M=None):
    p, d = Vector(p), Vector(d).normalized(); e = d.cross(Vector((0, 0, 1))); e = e.normalized() if e.length > .1 else Vector((1, 0, 0)); f = e.cross(d)
    add(m, [p - e * w, p + e * w, p + f * w * .8, p + d * L], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], False, M)


def shag(c, R, h, seed, ms=('fur', 'fur_d', 'fur_l'), M=None, rows=3, L=2.2, arc=(0, 2 * pi)):
    """a heap of furs: a low dome, tufts combed outwards and down over it; R = (x, y) radii"""
    q = random.Random(seed); x, y, z = c; base = at(x, y, z, s=(R[0], R[1], h))
    ball(ms[0], (0, 0, 0), (.96, .96, .96), 9, 3, M @ base if M else base)
    for r in range(rows):
        k = 1 - r / rows * .8; n = max(5, int(2.6 * (R[0] + R[1]) * k / L * .9)); hh = z + h * math.sqrt(max(0, 1 - (k * .95) ** 2)); m = ms[(r + seed) % len(ms)]
        for i in range(n):
            a = arc[0] + (arc[1] - arc[0]) * (i + (r % 2) / 2 + q.uniform(-.2, .2)) / n; tuft(m if q.random() < .75 else ms[(r + 1 + seed) % len(ms)], (x + math.cos(a) * R[0] * k * .92, y + math.sin(a) * R[1] * k * .92, hh), (math.cos(a), math.sin(a), -.25 - .5 * k + q.uniform(-.15, .25)), L * q.uniform(.75, 1.25), L * .36, M)


def hide(m, M, w, l, seed, edge=.16):
    """a stretched pelt in the XY plane of M, l long along Y, its rim torn"""
    q = random.Random(seed); O = [(0, 1), (.28, .84), (.62, 1.02), (.78, .8), (.58, .5), (.62, 0), (.6, -.42), (.86, -.78), (.7, -1.0), (.34, -.8), (.1, -.95), (0, -1.25)]
    O += [(-x, y) for x, y in O[-2:0:-1]]; V = [(x * w / 2 * q.uniform(1 - edge, 1 + edge), y * l / 2 * q.uniform(1 - edge / 2, 1 + edge / 2), q.uniform(-.1, .1)) for x, y in O]; n = len(V)
    add(m, V + [(0, 0, .22), (0, 0, -.12)], [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)], False, M)


def lantern(p, s=1, M=None):
    q = at(*p, s=s); q = M @ q if M else q
    cyl('iron', (0, 0, 0), .62, .22, 6, M=q); cyl('lamp', (0, 0, .24), .42, .95, 6, .34, M=q); cyl('iron', (0, 0, 1.2), .62, .5, 6, .12, M=q)
    for k in range(3):
        a = 2 * pi * k / 3; tube('iron', [(math.cos(a) * .55, math.sin(a) * .55, .1), (math.cos(a) * .5, math.sin(a) * .5, 1.3)], .07, 3, False, q, False)
    tube('iron', [(-.3, 0, 1.6), (-.25, 0, 2.05), (.25, 0, 2.05), (.3, 0, 1.6)], .06, 3, False, q, False)


def crate(M, s=2.2):
    box('wood', (0, 0, s / 2), (s, s, s), M)
    for z in (.14, .86):
        box('wood_d', (0, 0, s * z), (s * 1.06, s * 1.06, s * .13), M)


def fish(M, s=1, m='fish'):
    O = [(1.5, 0, .02), (.7, .42, .3), (-.3, .4, .28), (-1.1, .12, .1)]; vs = []
    for x, y, z in O:
        vs += [(x * s, y * s, .05), (x * s, 0, (z + .1) * s), (x * s, -y * s, .05)]
    vs += [(-1.8 * s, .5 * s, .08), (-1.8 * s, -.5 * s, .08)]
    add(m, vs, [(i * 3 + j, i * 3 + 3 + j, i * 3 + 4 + j, i * 3 + 1 + j) for i in range(3) for j in range(2)] + [(9, 12, 10), (10, 13, 11), (10, 12, 13)], False, M)


def camp():
    """the trappers' camp: an ochre tent, its lantern still burning, the loaded sledge, snow shoes, hides on a stretcher"""
    q = random.Random(3); T = at(3.5, 3, 0, rz=8)
    for s in (-1, 1):  # the tent: open to the front, the cloth sags between the poles
        sheet('canvas', lambda u, v, s=s: (s * (5.6 * v + .25 * math.sin(u * 8)), -5.4 + 10.8 * u - (.7 if v > .9 else 0), 8.2 - 8.4 * v - .7 * math.sin(v * pi) - .35 * math.sin(u * pi)), 5, 4, off=.12, M=T)
        tube('wood_d', [(s * 5.9, -5.7, -1), (-s * .9, -5.9, 9.6)], .26, 5, M=T)
        sheet('canvas_d', lambda u, v, s=s: (s * (.3 + 5.0 * v), -5.5 + 1.5 * u * v, 7.6 - 7.4 * v * (1 - .1 * u)), 3, 4, off=.1, M=T)  # the flaps, turned back
        tube('rope', [(s * 5.2, -4.6, 1.2), (s * 8.2, -6.6, -.6)], .1, 3, M=T, caps=False)
    tube('wood_d', [(0, -6.2, 8.5), (0, 5.6, 8.3)], .24, 5, M=T); add('canvas_d', [(-5.6, 5, 0), (5.6, 5, 0), (0, 5.2, 8.1)], [(0, 1, 2), (2, 1, 0)], False, T)
    shag((0, 1, .2), (3.6, 4.4), .9, 4, ('fur', 'fur_l', 'fur_d'), T, 2)
    lantern((1.0, -4.2, .1), 1.5, T); tube('iron', [(0, -5.6, 8.3), (0, -5.7, 6.9)], .07, 3, M=T); lantern((0, -5.7, 4.2), 1.25, T)
    S = at(-9.6, -1.6, 0, rz=-24)  # the sledge
    for s in (-1, 1):
        tube('wood', spline([(s * 1.9, 5.4, .3), (s * 1.9, -3, .3), (s * 1.9, -5.8, .9), (s * 1.7, -7.2, 2.9), (s * 1.5, -6.6, 4.1)], 2), .26, 5, M=S)
        for y in (-3, .6, 4.2):
            tube('wood_d', [(s * 1.9, y, .3), (s * 1.6, y, 1.6)], .2, 4, M=S)
        tube('wood', [(s * 1.6, 4.6, 1.6), (s * 1.7, 6.2, 5.2)], .22, 4, M=S)
    tube('wood', [(-1.7, 6.2, 5.2), (1.7, 6.2, 5.2)], .24, 4, M=S); tube('wood', [(-1.6, -6.7, 4.1), (1.6, -6.7, 4.1)], .22, 4, M=S)
    for k in range(5):
        box('wood', (-1.6 + k * .8, .2, 1.75), (.62, 9.6, .22), S)
    crate(S @ at(-.5, 2.8, 1.9, rz=6), 2.4); crate(S @ at(.4, -.4, 1.9, rz=-9), 2.0); shag((0, -3, 2.2), (1.5, 1.4), 1.3, 5, ('fur_l', 'fur', 'fur'), S, 2, 1.3)
    for y in (2.8, -.4):
        tube('rope', [(-1.8, y, 1.7), (-1.4, y, 4.2), (.4, y, 4.6), (1.5, y, 4.0), (1.8, y, 1.7)], .11, 3, M=S, caps=False)
    H = at(12.2, 1.2, 0, rz=-24, rx=-12)  # the stretcher with a hide
    for s in (-1, 1):
        tube('wood', [(s * 2.7, 0, -1.5), (s * 2.4, 0, 8)], .24, 5, M=H); tube('wood', [(-3.1, 0, 4.2 + s * 3.0), (3.1, 0, 4.2 + s * 3.0)], .2, 4, M=H)
    hide('fur_l', H @ at(0, -.1, 4.2, rx=90), 4.3, 5.0, 4)
    for x, z in ((-1.6, 6.2), (1.6, 6.2), (-1.5, 1.9), (1.5, 1.9)):
        tube('rope', [(x, -.1, z), (x * 1.55, 0, z * 1.02)], .07, 3, M=H, caps=False)
    F = at(-2.6, -7.2, 0)  # the fire in a ring of stones
    for k in range(7):
        a = 2 * pi * k / 7; rock('rock', (math.cos(a) * 1.7, math.sin(a) * 1.7, .2), (.72, .6, .6), k, 9, M=F)
    for k in range(4):
        a = k * 1.6 + .3; tube('wood_d', [(math.cos(a) * 1.3, math.sin(a) * 1.3, .2), (-math.cos(a) * .3, -math.sin(a) * .3, 1.1)], .24, 4, M=F)
    for k in range(6):
        a = k * 1.05; tuft('fire', (math.cos(a) * .55, math.sin(a) * .55, .35), (-math.cos(a) * .22, -math.sin(a) * .22, 1), q.uniform(1.4, 2.8), .42, F)
    for k, (x, rz) in enumerate(((8.6, 12), (10.2, -10))):  # snow shoes stuck in the snow
        M = at(x, -4.6 + k, 2.6, rz=rz, rx=80); O = [(math.cos(a) * 1.0, math.sin(a) * 2.6 - (.7 if math.sin(a) < -.9 else 0), 0) for a in [2 * pi * j / 10 for j in range(11)]]; tube('wood', O, .15, 4, M=M, caps=False)
        for j in (-1.2, 0, 1.2):
            tube('rope', [(-.9, j, 0), (.9, j, 0)], .07, 3, M=M, caps=False)
        tube('rope', [(0, -2.4, 0), (0, 2.4, 0)], .07, 3, M=M, caps=False)
    crate(at(-1.6, 6.4, 0, rz=20), 2.8); crate(at(-4.6, 7.2, 0, rz=-8), 2.2)


def fangs():
    """the Mouth of Icicles: the way out between two worn pillars of ice, long teeth of every length over it; 26 wide and 17 high in the middle"""
    q = random.Random(17); F = Field((-28, -8, -5), (28, 9, 30), .6, 17)
    F.tube('ice', [(-22, 2, -6), (-21, 2, 8), (-19, 1.6, 18), (-12, 1.2, 25), (0, 1.4, 26.6), (12, 1.2, 25.2), (19.4, 1.6, 18), (21, 2, 8), (22, 2, -6)], [5.2, 4, 3.4, 3.4, 3.0, 3.6, 3.3, 4.2, 5.4], 1, warp=1.0, size=6)
    F.tube('ice', [(-17.8, -.8, 20), (-18.4, -1.8, 9), (-18.6, -3.4, -4)], [1.2, 1.6, 2.8], 1); F.tube('ice', [(18, -1, 21), (18, -2, 9), (19.4, -3.6, -4)], [1, 1.3, 2.4], 1)
    for x, w, z, n, L in ((-15, 3.4, 21.4, 5, 11), (-6.6, 4.4, 24, 6, 6), (3.4, 4.6, 24.2, 6, 5), (12.4, 4.2, 22.4, 6, 9.6)):
        lip(F, x, -.6, z, w, 2, q, n, L)
    block(F, (-21.6, -4.8, 0), 2.6, 8, (-.4, -.4), 711); block(F, (22, -4.4, 0), 2.2, 5.4, (.5, -.3), 712); drift(F, -19, -5.6, 6, 1.8); drift(F, 20, -5.4, 7, 2.2)
    body(F, 780, lambda x, y, z: (z > -3.4) & (y < 5))


def door():
    """the mouth of a passage: old ice grown down both sides, a roll of it over the way with a fringe of icicles; 26 clear, 18 high"""
    q = random.Random(27); F = Field((-28, -8, -5), (28, 8, 29), .6, 27)
    F.tube('ice', [(-21, 1, -6), (-20.4, 1, 6), (-18.6, .6, 15), (-11, 0, 21.4), (1, .4, 23), (12, 0, 21.6), (19, .6, 15), (21, 1, 5), (21.6, 1, -6)], [4.6, 3.4, 2.8, 2.4, 2.7, 2.3, 2.9, 3.6, 4.8], 1, warp=.9, size=6)
    F.tube('ice', [(-24, 2.6, -6), (-24, 2.6, 24)], 4, 1.6, warp=.6); F.tube('ice', [(24, 2.6, -6), (24, 2.6, 24)], 4, 1.6, warp=.6); F.tube('ice', [(-17.4, -1.6, 16), (-18.6, -2.4, 7), (-19.4, -3.6, -4)], [.8, 1.2, 2.2], 1)
    for x, w, z in ((-14, 2.6, 18.6), (-5.4, 3, 21), (4.6, 3.4, 21.4), (14.2, 2.4, 18.8)):
        lip(F, x, -.8, z, w, 1.8, q, 3, 3.2 if abs(x) < 12 else 6, r=(.4, .8))
    block(F, (-20.6, -4.6, 0), 2.2, 6, (.4, -.4), 821); drift(F, -21, -5, 6, 2); drift(F, 21.4, -4.6, 7, 2.6)
    body(F, 1000, lambda x, y, z: (z > -3.4) & (abs(x) < 26))


def icehole():
    """fishing on the lake: chopped blocks round the hole (one with a fish in it), a stool, a rod, a catch, a warm lantern"""
    q = random.Random(9); R = 5.0
    for k in range(11):
        a = 2 * pi * k / 11 + q.uniform(-.1, .1); s = q.uniform(.8, 1.35)
        if k in (8, 9):
            continue
        M = at(math.cos(a) * R, math.sin(a) * R, .2, rz=math.degrees(a) + q.uniform(-18, 18), rx=q.uniform(-10, 10), ry=q.uniform(-12, 12)); cut([(x * .95 * s, y * 1.3 * s, z * s) for x in (-1, 1) for y in (-1, 1) for z in (-.5, 1.1)], M, 'ice' if k % 3 else 'ice_d', 'ice', .13, 'snow' if k % 2 else None)
    B = at(-8.4, 2.2, 0, rz=-14); cut([(x * 2.6, y * 1.5, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 3.6)], B, 'ice', 'ice', .2, 'snow')  # the block with a frozen fish
    add('fish_d', [B @ Vector((x * 1.35, -1.54, 1.75 + z * 1.35)) for x, z in ((1.45, 0), (.9, .42), (0, .6), (-.7, .3), (-1.35, .62), (-1.2, 0), (-1.35, -.55), (-.7, -.25), (0, -.5), (.9, -.36))], [tuple(range(9, -1, -1))])
    for M, s in ((at(-7, -3.4, .1, rz=30), 1.2), (at(-5.4, -4.6, .1, rz=80), 1.0), (at(-8.4, -5.0, .1, rz=-20), 1.35)):
        fish(M, s)
    S = at(6.2, -4.6, 0, rz=40); cyl('wood', (0, 0, 1.7), 1.25, .4, 8, M=S); shag((0, 0, 2.1), (1.15, 1.15), .3, 3, ('fur', 'fur_l'), S, 1, .8)
    for k in range(3):
        a = 2 * pi * k / 3; tube('wood_d', [(math.cos(a) * 1.2, math.sin(a) * 1.2, -.3), (math.cos(a) * .5, math.sin(a) * .5, 1.8)], .17, 4, M=S)
    tube('wood', [(7.6, -2.4, -.6), (5.6, -1.5, 3.4), (2.2, -.4, 6.0), (.9, 0, 5.8)], [.2, .16, .1, .05], 4); tube('rope', [(.9, 0, 5.8), (.6, .2, -.8)], .04, 3, caps=False)
    lantern((8.6, -5.4, 0), 1.7); crate(at(9.8, -1.8, 0, rz=24), 2.4); tube('wood_d', [(3.4, 6.2, 0), (4.6, 6.6, 6.2)], .18, 4); tube('iron', [(3.5, 6.23, .4), (3.2, 6.1, -1.4)], [.3, .05], 4)


# ------------------------------------------------------------------------------------------------ the Harpies' Chimney
def nest(M, R, seed, eggs=3, lift=0, thin=1):
    q = random.Random(seed)
    for k in range(int(7.4 * R ** .8 * thin)):
        a = k * 2.4 + q.uniform(-.3, .3); r = R * q.uniform(.78, 1.05); z = q.uniform(0, R * .42); L = R * q.uniform(.42, .85); t = a + pi / 2 + q.uniform(-.5, .5); c = Vector((math.cos(a) * r, math.sin(a) * r, z)); d = Vector((math.cos(t), math.sin(t), q.uniform(-.25, .35)))
        tube('wood' if k % 3 else 'wood_d', [c - d * L, c + d * L * .2 + Vector((0, 0, .1 * R)), c + d * L], [.24, .22, .04], 3, False, M, False)
    lathe('wood_d', ([(.1, -.34 * R), (R * .66, -.26 * R)] if thin < 1 else []) + [(R * .95, -.1 * R), (R * .98, .18 * R), (R * .6, .2 * R), (.1, .06 * R)], 9, M)
    for k in range(eggs):
        a = 2 * pi * k / max(1, eggs) + .6; ball('egg', (math.cos(a) * R * .3, math.sin(a) * R * .3, R * .3 + lift), (R * .2, R * .2, R * .28), 8, 5, M)
    for k in range(int(R * 2)):
        a = q.uniform(0, 6.3); p = Vector((math.cos(a) * R, math.sin(a) * R, R * .25)); d = Vector((math.cos(a), math.sin(a), q.uniform(-.2, .9))).normalized(); e = Vector((-math.sin(a), math.cos(a), 0)) * R * .1; L = R * q.uniform(.32, .55); m = 'feather' if k % 2 else 'feather_l'
        add(m, [p, p + d * L * .5 + e, p + d * L, p + d * L * .5 - e], [(0, 1, 2, 3), (3, 2, 1, 0)], False, M)


def eaves(F, P, T):
    """a soft roll of snow along the front rim P of a cap, icicles at T (0..1 along it) with their roots in the roll, close to the rock"""
    P = [Vector(p) for p in P]; k = len(P) - 1; d = P[-1] - P[0]; o = Vector((d.y, -d.x, 0)).normalized(); tube('snow', [p + o * (.3 if 0 < i < k else -.05) for i, p in enumerate(P)], [.2] + [.46] * (k - 1) + [.2], 5)
    for t, L in T:
        i = min(k - 1, int(t * k)); p = P[i].lerp(P[i + 1], t * k - i) + o * .42 + Vector((0, 0, -.2))
        while L > 1 and F.val([p - Vector((0, 0, L))])[0] < -.2:
            L -= .2
        icicle(p, L, .27, 'ice', 3 if L < 2.4 else 4, (0, 0), 'ice_l')


def needles():
    """three stacks of split dark rock under the shaft with the harpies' nests on their heads: ledges, cracks, snow; 34, 24 and 15 over the foot"""
    q = random.Random(3); F = Field((-20, -11, -14), (20, 13, 27), .52, 7); H = []
    for c, h, r0, r1, sd in (((2, 3.4), 21.6, 7.4, 3.6, 1), ((-10.6, .6), 11.5, 5.6, 3.2, 2), ((11, -1.6), 3.4, 5.2, 3.4, 3)):
        z = -14; k = 0; x, y = c
        while z < h - .5:
            th = min(q.uniform(6, 9.5), h - z); th = h - z if h - z - th < 3.4 else th; f = max(0, min(1, z / max(h, 1))); r = r1 + (r0 - r1) * (1 - f) ** 1.3 + (1.4 if z < -4 else 0)
            for j in range(3):  # each storey: three split pillars, broken off at their own height, set back from the one under it
                a = 2 * pi * j / 3 + k * 1.1 + sd; e = r * .46; t = z + th - (0 if z + th >= h else q.uniform(0, 3.4)); rr = r * q.uniform(.56, .72); P = []
                for g, zz in ((1.06, z - 2.5), (1.0, (z + t) / 2), (.86, t)):
                    P += [(x + math.cos(a) * e + math.cos(b) * rr * g * q.uniform(.86, 1.14), y + math.sin(a) * e + math.sin(b) * rr * g * q.uniform(.86, 1.14), zz + (q.uniform(-.8, .8) if g < 1 and t < h else 0)) for b in [2 * pi * i / 5 + j + k for i in range(5)]]
                F.hull('rock', P, .22, .2, warp=.22, size=2.4)
                if t < h - 1 and t > -6:
                    F.snow((x + math.cos(a) * e, y + math.sin(a) * e, t), (rr * 1.25, rr * 1.25, 1.8), 1.0)
            z += th; k += 1
        for j in range(3):  # clefts down its face
            a = -pi / 2 + (j - 1) * .8 + q.uniform(-.2, .2); rr = r0 * .86; F.tube('rock', [(x + math.cos(a) * rr, y + math.sin(a) * rr, -8 + j * 3), (x + math.cos(a + .15) * rr * .86, y + math.sin(a + .15) * rr * .86, h * .3), (x + math.cos(a) * r1 * 1.05, y + math.sin(a) * r1 * 1.05, h * .8)], [.2, .55, .2], .25, cut=True)
        H.append((x, y, h))
    body(F, 1850, lambda x, y, z: (z > -13) & (y < 9))
    for P, T in ((((-14.8, -2.3, 5.2), (-12.6, -4.2, 4.7), (-11.0, -4.1, 4.5)), ((.3, 1.5), (.52, 2.9), (.8, 2.1))), (((-4.2, 2.4, 8.1), (-2.7, .4, 7.9), (-1.3, -.3, 8.2)), ((.36, 2.2), (.6, 3.4), (.84, 1.7))),
                 (((7.4, -6.5, 3.1), (9.0, -7.6, 3.1), (9.9, -7.6, 3.4), (11, -6.3, 3.2)), ((.26, 1.8), (.42, 3.4), (.62, 2.4)))):
        eaves(F, P, T)
    for (x, y, z), R, s in zip(H, (6.0, 4.8, 4.2), (1, 2, 3)):
        nest(at(x, y, z + .5, rz=s * 40), R, s, 3 if s < 3 else 2, R * .2 if s < 3 else 0)
    # the climbers' ropes: slack, straight onto the iron hooks, their loose ends frayed
    for P in (((-1.6, -.8, 14.6), (-5.4, -4.6, 8.0), (-8.0, -4.4, 8.6), (-10.4, -3.2, 11.0), (-10.6, -3.9, 8.6)), ((5.4, 0, 13.4), (4.9, -3.4, 6.0), (6.8, -6.9, 2.0), (6.85, -7.5, .2))):
        W = spline(P, 4); W = W[:-4] + W[-1:]; tube('rope', W, .17, 4); e = W[-1]
        for k in range(3):
            a = 2.1 * k + .4; tube('rope', [e + Vector((0, 0, .15)), e + Vector((math.cos(a) * .3, math.sin(a) * .3, -.75 - .2 * k))], [.12, .02], 3, caps=False)
        for h in (P[0], P[-2]):
            h = Vector(h); tube('iron', [h + Vector((0, 2.0, .1)), h + Vector((0, -.4, 0)), h + Vector((0, -.6, .5))], [.2, .2, .1], 4)


def crag():
    """a buttress of split rock with a nest on its shoulder; 18 wide, 20 high"""
    F = Field((-12, -8, -5), (12, 9, 23), .5, 12)
    for c, r, h, l in (((-5.4, 3.4, 0), 4.6, 19, (-.6, .8)), ((1, 2.4, 0), 5.4, 14, (.2, .4)), ((6.4, 2.4, 0), 4.0, 8.4, (.8, .2)), ((-2.6, -2.4, 0), 3.4, 6.4, (-.2, -.4)), ((3.4, -2.6, 0), 2.6, 3.6, (.2, -.4))):
        block(F, c, r, h, l, int(900 + c[0] * 10), n=6, z0=-6, m='rock', k=.86, soft=.2)
    for x, z in ((-1, 9), (.6, 8.6), (3, 9.4), (5.6, 5.6)):
        F.hang.append(((x, -1.6 if z > 8 else -.6, z), 2.4 + abs(x) * .4, .4, (0, 0)))
    drift(F, -5, -4.8, 6, 1.6); drift(F, 6, -4.4, 6, 1.4); z = surf(F, 1, y=2.2) or 14; body(F, 660, lambda x, y, z: (z > -3) & (y < 6), flat=True); nest(at(1, 1.8, z), 4.2, 6, 2)


def bivouac():
    """the climbers' camp on a ledge of the rock wall: an ochre tent on planks 16 up, its beams let into the rock, a lantern, a rope ladder down the rock face"""
    q = random.Random(4); F = Field((-14, -6, -5), (14, 12, 36), .56, 4)
    for c, r, h, l in (((-7.6, 5.4, 0), 6, 27, (.4, 1)), ((0, 6.2, 0), 7, 34, (-.4, 1)), ((8, 5.6, 0), 5.6, 22, (.6, .8)), ((-9.4, .6, 0), 4, 9, (-.6, .4)), ((-1.4, 1.2, 0), 5.6, 14.4, (0, .4)), ((6.6, .8, 0), 4.6, 12, (.4, .6))):
        block(F, c, r, h, l, int(950 + c[0] * 10), n=6, z0=-6, m='rock', k=.86, soft=.2)
    drift(F, -6, -3.6, 7, 1.8); drift(F, 7, -3.4, 6, 1.6); z = 16
    f = lambda x, z: next((v for v in (surf(F, x + d, z=z) for d in (0, .6, -.6, 1.2, -1.2)) if v is not None), 3)
    for x in (-5.4, -.4, 5.0):  # beams into the rock, struts from under them to the wall
        tube('wood_d', [(x, 5, z), (x, -6.6, z)], .36, 5); y = f(x, 9.6); tube('wood', [(x, y + 3, 7.4), (x, -5.0, z - .3)], .32, 5)
    for x in (-5.4, 5.0):
        y = f(x * .8, 27); tube('rope', spline([(x, -6.4, z + .2), (x * .92, (y - 6) / 2 - .3, z + 4.6), (x * .8, y + .6, 27)], 3), .13, 4); tube('iron', [(x * .8, y + .8, 27), (x * .8, y - .4, 27)], .2, 4)
    F.hang += [((x, f(x, zz) + .3, zz), L, .4, (0, 0)) for x, zz, L in ((-9, 7.6, 2.4), (-3, 12.8, 3), (7.6, 11, 2.6), (8.6, 10.6, 1.6))]; body(F, 900, lambda x, y, z: (z > -3) & (y < 8.5), flat=True)
    for k in range(8):
        box('wood', (q.uniform(-.3, .3), -6.4 + k * 1.05, z + .4), (12.2 + q.uniform(-.7, .7), .9, .24), None, (0, q.uniform(-1, 1), q.uniform(-1.6, 1.6)))
    for s in (-1, 1):
        sheet('canvas', lambda u, v, s=s: (-5.0 + 9.6 * u, -2.5 + s * 3.0 * v, z + 6.4 - 5.9 * v - .6 * math.sin(v * pi) - .5 * math.sin(u * pi)), 5, 3, off=.12)
    add('canvas_d', [(4.5, -5.4, z + .6), (4.5, .4, z + .6), (4.5, -2.5, z + 6.2)], [(0, 1, 2), (2, 1, 0)]); sheet('canvas_d', lambda u, v: (-5.0 - 1.8 * u * v, -2.5 - 2.9 * v, z + 6.2 - 5.6 * v), 2, 3, off=.1)
    tube('wood_d', [(-5.8, -2.5, z + 6.5), (5.4, -2.5, z + 6.4)], .18, 4); lantern((-5.4, -6.9, z - 2.7), 1.6); tube('rope', [(-5.4, -6.9, z + .3), (-5.4, -6.9, z - .2)], .08, 3); lantern((2.2, -5.8, z + .5), 1.2)
    y = [min(f(2.8, zz), 2) - .45 for zz in (12, 8.4, 5)]; L = lambda s: spline([(2.8 + s, -6.6, z + .3), (2.9 + s, (y[0] - 6.6) / 2, z - 2.2), (2.8 + s, y[0], 12), (2.9 + s, y[1], 8.4), (3.0 + s, y[2], 5)], 3)  # from the planks to the rock and down it
    A, B = L(-.95), L(.95); tube('rope', A, .13, 4); tube('rope', B, .13, 4)
    for i in range(1, len(A) - 1):
        tube('wood', [A[i] + Vector((-.25, 0, 0)), B[i] + Vector((.25, 0, .15 * math.sin(i * 2)))], .14, 4)


def shaft():
    """round the hole of the Chimney (origin: its middle, z = the rim of the vault): broken ice hangs into the shaft, the pale sky at its top"""
    q = random.Random(6); F = Field((-24, -24, -11), (24, 24, 30), .8, 6); R = 17.6; n = 11
    for k in range(n):
        a = 2 * pi * (k + q.uniform(-.2, .2)) / n; d = R + q.uniform(-.4, 1.6); L = q.uniform(2, 8); w = q.uniform(3.4, 5.4); u, t = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)); P = []
        for e, z, f in ((d + q.uniform(-1.4, .6), 32, 1), (d + 6, 32, 1), (d - .4, 8, 1.1), (d + 6, 8, 1.1), (d + 1, -L, .4), (d + 4, -L + 2, .4)):
            P += [(u[0] * e + t[0] * i * w * f, u[1] * e + t[1] * i * w * f, z + i) for i in (-1, 1)]
        F.hull('ice', P, .6, .35, warp=.4, size=4)
        for j in range(2):
            F.hang.append(((u[0] * (d + 1.8) + t[0] * (j * 3 - 1.5), u[1] * (d + 1.8) + t[1] * (j * 3 - 1.5), -L * .35), q.uniform(3, 7.5), .75, (0, 0)))
    body(F, 560, lambda x, y, z: (z < 29) & (np.hypot(x, y) < 21.5), flat=True)
    add('sky', [(math.cos(2 * pi * j / 14) * 22, math.sin(2 * pi * j / 14) * 22, 28.6) for j in range(14)], [tuple(range(13, -1, -1))])


# --------------------------------------------------------------------------------------------------- the Yeti King's Den
def tuskcurve(P, r, M=None, m='tusk'):
    W = spline(P, 3); n = len(W); tube(m, W, [r * (1 - .9 * (i / (n - 1)) ** 1.6) for i in range(n)], 7, M=M)
    for i, f in ((1, 1.12), (3, 1.08)):
        tube('tusk_d', [W[i], W[i].lerp(W[i + 1], .6)], r * f * (1 - .9 * (i / (n - 1)) ** 1.6), 7, False, M)


def helm(M, s=1.0):
    lathe('iron', [(.95 * s, 0), (1.0 * s, .7 * s), (.72 * s, 1.35 * s), (.1, 1.75 * s)], 8, M); box('iron', (0, -.95 * s, .1 * s), (.3 * s, .2 * s, 1.0 * s), M); lathe('gold', [(1.0 * s, .02), (1.09 * s, .05), (1.09 * s, .3 * s), (1.0 * s, .34 * s)], 8, M)


def throne():
    """the seat of the Yeti King: a heap of glacier ice he broke himself, hides thrown over it, the tusks of mammoths stuck round it (one is
    broken), behind it a low wall of leaning slabs with light in its cracks; plunder lies where it fell. 38 wide, 29 high"""
    q = random.Random(1); F = Field((-22, -14, -5), (22, 11, 28), .5, 1)
    for c, r, h, l, n in (((-5.6, -3, 0), 7.4, 1.9, (0, 0), 7), ((6.4, -1.4, 0), 8.2, 2.4, (0, 0), 7), ((-1, 1.6, 0), 8.6, 4.4, (.2, 0), 7), ((.6, 3.4, 0), 6.6, 6.6, (0, 0), 6), ((2.2, -8.4, 0), 4.6, 1.0, (0, 0), 6)):  # the heap: ledges, not stairs
        P = [(c[0] + math.cos(a) * r * k * q.uniform(.86, 1.12), c[1] + math.sin(a) * r * .74 * k * q.uniform(.86, 1.12), z + q.uniform(-.35, .35) * (z > 0)) for a in [2 * pi * (j + q.uniform(-.25, .25)) / n for j in range(n)] for k, z in ((1.12, -5), (.94, h))]; F.hull('ice', P, .5, .3, warp=.3, size=3)
    block(F, (-7.4, 1.6, 0), 2.6, 10.6, (-.4, .4), 41, k=.9); block(F, (7.8, 2.2, 0), 3.0, 9.4, (.8, .2), 42, k=.9, n=6)
    for x, r, h, l, y in ((-14, 4.0, 15, -4.4, 8.4), (-8.2, 4.4, 21, -3.2, 8.8), (-2.6, 5.2, 19.6, -1.2, 7.8), (4.2, 5.4, 25, 1.4, 8.2), (10.8, 4.2, 18.4, 3.4, 8.6), (16, 3.4, 11, 4.4, 8)):  # the leaning wall behind
        block(F, (x, y, 0), r, h, (l, 1.0), int(500 + x * 3), n=5, k=.74, z0=-5, soft=.16)
    for x, z0, z1, w, b in ((-4.9, 8, 18.4, .55, .5), (1.6, 13, 20.6, .6, -.5), (7.6, 7.4, 17.4, .7, .5), (-10.8, 4, 11, .45, -.4)):
        cleft(F, x, lambda x, z: 5.0 + abs(x) * .05, z0, z1, w, 3.6, b, int(x * 3 + 50))
    drift(F, -13, -7, 6, 1.4); drift(F, 13.6, -6, 6.4, 1.8); DRIFT[0] = 0; body(F, 2350, lambda x, y, z: (z > -2.4) & (y < 9.5), flat=True)
    for m, (x, y, z), rz, rx, w, l, sd in (('fur', (-2.6, 3.6, 13.2), 7, 78, 11.5, 13, 1), ('fur_g', (4.4, 3.2, 11.6), -11, 76, 9.5, 11, 2), ('fur_g', (-3.0, -4.6, 4.5), -20, 26, 10, 10, 3), ('fur', (3.2, -7.0, 2.9), 22, 20, 10, 10, 5)):  # skins hung over the slabs and the ledges
        hide(m, at(x, y, z, rz=rz, rx=rx), w, l, sd, .1); q3 = random.Random(sd)
        for k in range(16):  # their hair
            u, v = q3.uniform(-.3, .3), q3.uniform(-.42, .4); M = at(x, y, z, rz=rz, rx=rx); lock(m, M @ Vector((u * w, v * l, .16)), M.to_3x3() @ Vector((q3.uniform(-.2, .2), -1, .1)), q3.uniform(1.6, 2.6), .5, .2)
    for c, r, m, rz, rx, dr in (((.6, 1.0, 7.3), (6.6, 4.0, .7), 'fur', 6, 3, .8), ((-.6, .2, 7.7), (5.0, 3.6, .6), 'fur_l', -14, 5, .7), ((.4, 2.9, 9.0), (4.4, 1.8, 1.3), 'fur_l', 4, 10, .2), ((-7.8, 1.0, 10.7), (2.4, 3.2, .5), 'fur_g', 10, 6, .7), ((8.6, 1.6, 9.5), (2.9, 2.8, .5), 'fur', -14, 6, .7)):
        pelt(c, r, m, rz, rx, n=11, drop=dr, hair=14)
    tuskcurve([(-10.4, -1, -1), (-15.6, -4.4, 5), (-18.4, -5.4, 12.6), (-16.8, -4, 21), (-10.8, -1.6, 28)], 1.75); tuskcurve([(-9.4, -6, -1), (-13.0, -9.4, 3), (-14.4, -10.8, 7.8), (-12.6, -10, 12)], 1.1)
    W = spline([(11, 0, -1), (16, -3.4, 5), (18.4, -4.6, 11.6), (17.6, -4, 17)], 4); n = len(W); tube('tusk', W, [1.85 * (1 - .32 * i / (n - 1)) for i in range(n)], 8); hull('tusk_d', [W[-1] + Vector((math.cos(a) * 1.1, math.sin(a) * 1.1, (.2, 1.8, .6, 2.6, .9, .3)[k])) for k, a in enumerate([k * pi / 3 for k in range(6)])] + [W[-1] + Vector((math.cos(a), math.sin(a), -.5)) for a in (0, 2, 4)])
    tuskcurve([(9.4, -5.4, -1), (12.6, -9.6, 2.4), (14.4, -11.8, 6.8), (13.4, -11.6, 11)], 1.05)
    for p, s in (((-7.4, -6.2, 1.9), 1.9), ((-9.8, -7.6, 1.2), 1.4), ((-5.2, -8.0, 1.2), 1.2), ((8.6, 1.0, 10.4), 1.3)):
        lantern(p, s)
    for x, y, z, a, t in ((9.4, -7.4, 1.0, -30, 60), (7.2, -8.4, .7, 50, -50), (11.4, -6.4, 1.6, 20, 0)):
        helm(at(x, y, z, rz=a, rx=t), 1.15)
    M = at(12.8, -4.8, 3.0, rz=-30, rx=62); lathe('gold', [(2.0, 0), (2.25, .1), (2.2, .3), (1.9, .32)], 10, M); lathe('iron', [(1.95, .05), (1.9, .28), (.7, .5), (.6, .85), (.05, 1.0)], 10, M)


def mammoth():
    """a hollow in the ice, 44 wide and 32 high, lit from its depth; a mammoth has slept in it since the first winter, its feet in the dark ice"""
    q = random.Random(21)
    # the depth: old ice laid down in crooked layers, each a step before or behind the next; dark, a little lighter behind the back of the beast
    nu, nv = 19, 15; V = []; T = {}; lay = lambda x, z: (z + 1.7 * math.sin(x * .17 + 1) + .8 * math.sin(x * .43)) / 4.1; bowl = lambda x, z: 6.6 - 6.0 * min(1.2, math.hypot(x / 24, ((z + 2) / 34 - .45) * 2)) ** 2.2
    step = [q.uniform(-.9, .9) for _ in range(14)]
    for j in range(nv + 1):
        for i in range(nu + 1):
            x = (i / nu * 2 - 1) * 24 + (q.uniform(-.7, .7) if 0 < i < nu else 0); z = -2 + 34 * j / nv + q.uniform(-.6, .6); V.append((x, bowl(x, z) + step[int(lay(x, z) + 2) % 14] + q.uniform(-.25, .25), z))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; b = a + nu + 1
            for t in ([(a, a + 1, b + 1), (a, b + 1, b)] if (i + j) % 2 else [(a, a + 1, b), (a + 1, b + 1, b)]):
                c = sum((Vector(V[k]) for k in t), Vector()) / 3; k = math.hypot((c.x + 1) / 19, (c.z - 21) / 13) + (-.2, .14, -.04, .24, 0)[int(lay(c.x, c.z) + 5) % 5] + q.uniform(-.1, .1); T.setdefault('ice' if k < .3 else 'ice_d' if k < .74 else 'deep' if k < 1.12 else 'abyss', []).append(t)
    for m, P in T.items():
        use = sorted({i for t in P for i in t}); k = {v: i for i, v in enumerate(use)}; add(m, [V[i] for i in use], [tuple(k[i] for i in t) for t in P])

    def vein(m, P, w, k=2):  # a crack on the depth's wall, thin at both ends
        W = spline([(x, bowl(x, z) - .75, z) for x, z in P], k); n = len(W) - 1; tube(m, W, [.03 + w * math.sin(pi * (i + .3) / (n + .6)) ** .7 for i in range(n + 1)], 3, caps=False)
    for P, w in (([(-22, 23.6), (-15, 25.4), (-8, 26.4), (0, 26.0)], .2), ([(3, 24.4), (10, 22.4), (17, 22.8), (22, 20.6)], .22), ([(12, 17.4), (17, 18.4), (22.4, 16.4)], .18), ([(-23, 17), (-19, 18), (-15.6, 17.2)], .16)):  # the seams of the layers
        vein('ice_l', P, w)
    for P, w in (([(4, 31), (6.4, 27.6), (5.4, 25), (9.4, 21.6), (12.6, 19.8), (13.4, 15)], .34), ([(6.4, 27.6), (11, 27), (15.4, 24)], .2), ([(9.4, 21.6), (14.6, 21.2), (19, 17.4)], .2), ([(-20, 27), (-17.6, 23.6), (-18.8, 20), (-16.6, 16)], .3), ([(-17.6, 23.6), (-13.4, 23.8), (-11, 26.4)], .18)):  # the cracks, light far behind them
        vein('glow_d', P, w)
    # the beast, its side to the hall, its head to the left: 28 long, 23 high, 6 deep
    F = Field((-20, -4.6, -1), (14, 5.4, 26), .36, 5); B = lambda c, r, k=1.6, m='mam', **a: F.ball(m, c, r, k, **a)
    B((-3.6, .4, 16.6), (5.6, 2.9, 6.0)); B((1.4, .4, 13.4), (8, 3.2, 5.6)); B((7.8, .4, 11.6), (4.6, 2.8, 5.2)); B((0, .4, 10), (6.4, 2.7, 3.4))
    B((-10.6, .4, 16.2), (3.0, 2.2, 4.0), 1.2); B((-9.9, .4, 20.4), (2.2, 1.7, 1.9), 1.2); B((-12.2, .4, 14.2), (1.9, 1.6, 2.6), 1.0)
    F.tube('mam', spline([(-12.6, .4, 15.4), (-14.2, .3, 11.4), (-14.8, 0, 7.4), (-14.0, -.4, 4.0), (-14.8, -.8, 2.4), (-16.4, -1, 2.8)], 3), [1.9, 1.8, 1.7, 1.55, 1.45, 1.35, 1.25, 1.15, 1.05, .98, .9, .82, .74, .66, .58, .5], .9)
    for x, y, x1, r in ((-5.4, -1.5, -5.8, 1.9), (-2.4, 2.1, -1.6, 1.8), (7.0, -1.4, 8.4, 2.0), (4.6, 2.2, 5.2, 1.8)):
        F.tube('mam', [(x, y, 11), (x * .98, y * 1.1, 6), (x1, y * 1.1, 3), (x1, y * 1.1, -.4)], [r * 1.35, r, r * .78, r * .98], 1.0)
    F.ball('mam_l', (-8.4, -2.1, 16.4), (1.3, .55, 2.3), .3); F.tube('mam', [(11.6, .4, 13), (13, .3, 9.6), (12.8, .2, 6)], [.8, .45, .2], .8)
    F.ball('mam_h', (-10, .4, 21.2), (1.9, 1.5, 1.4), .3); F.ball('hole', (-12.2, -1.36, 15.3), (.3, .26, .34), .05)

    def tone(T, c, n, op, th, near=None):  # four browns: the light falls on the back and the flank, the belly and the far legs stay dark
        o = T.copy(); i = T == 'mam'; k = near(n[:, 2] * .5 - n[:, 1] * .35 + (c[:, 2] - 11) * .045 + .22 * np.sin(c[:, 0] * .9 + 1.4 * np.sin(c[:, 2] * .5)), 1)
        o[i & (k < .02)] = 'mam_d'; o[i & (k > .5)] = 'mam_l'; o[i & (k > .86)] = 'mam_h'; o[i & (c[:, 1] > 1.4) & (c[:, 2] < 12)] = 'mam_d'; return o
    fr = lambda x, z: surf(F, x, z=z); body(F, 1400, lambda x, y, z: (z > .2) & (y < 3.4), tone)

    def coat(ms, n, X, Z, L0, L1, w, lean):  # a row of heavy locks on the flank, tone by tone (the first is the most common)
        for k in range(n):
            x = X[0] + (X[1] - X[0]) * (k + q.uniform(.1, .9)) / n; z = Z(x) + q.uniform(-1, 1); y = fr(x, z)
            if y is not None and y < 2:
                lock(ms[0 if q.random() < .55 else 1 + k % (len(ms) - 1)], (x, y - .04, z), (lean + q.uniform(-.25, .25), -.16, -1), q.uniform(L0, L1), w * q.uniform(.75, 1.3))
    belly = lambda x: 9.4 + .25 * math.sin(x * 1.3)
    coat(('mam_d', 'mam'), 26, (-9, 11), lambda x: belly(x) - .4, 3.8, 6.4, .8, .12); coat(('mam', 'mam_l', 'mam_d'), 26, (-9.4, 11.4), lambda x: belly(x) + 2.4, 3.2, 5.2, .82, .15); coat(('mam_l', 'mam', 'mam_h'), 22, (-8.6, 10.6), lambda x: 14.4 - max(0, x) * .24, 2.8, 4.8, .78, .22)
    coat(('mam_l', 'mam_h', 'mam'), 20, (-8.4, 10), lambda x: 17.2 - max(0, x + 1) * .42, 2.6, 4.2, .76, .25); coat(('mam_h', 'mam_l'), 14, (-7.6, 1.8), lambda x: 20.2 - abs(x + 3.4) * .3, 2.0, 3.6, .7, .3)
    coat(('mam', 'mam_d', 'mam_l'), 9, (-12.6, -9), lambda x: 13.6, 1.8, 3.6, .5, .1); coat(('mam_h', 'mam_l'), 8, (-12.2, -8.6), lambda x: 19.6, 1.4, 2.8, .5, .2); coat(('mam_d', 'mam'), 5, (-9.4, -7.4), lambda x: 14.6, 1.6, 2.6, .42, .1)
    for x in (-5.6, 7.4):
        coat(('mam', 'mam_d'), 7, (x - 1.9, x + 2.1), lambda x: 6.8, 2.2, 3.6, .58, .05)
    for k in range(16):  # the crest
        x = -10.8 + k * 1.35; z = surf(F, x, y=.4)
        if z:
            lock('mam_l' if k % 3 else 'mam_h', (x, .1, z - .5), (1, -.1, .3 - k * .03), q.uniform(1.6, 2.8), .6, .6)
    for s, P in ((-1, [(-11.0, .2, 14.4), (-12.8, -2.4, 9.4), (-15.6, -3.8, 6.6), (-19.2, -4.0, 6.8), (-21.0, -3.0, 10.0), (-20.0, -1.8, 13.4)]), (1, [(-11.8, 1.6, 13.2), (-13.8, 2.4, 9.8), (-16.8, 2.0, 8.2), (-19.0, .8, 10.2), (-18.6, -.2, 13.2)])):
        tuskcurve(P, .98 if s < 0 else .85)
    for x, z, L, w, m in ((-12.9, 13.9, 2.6, .55, 'mam'), (-12.2, 14.3, 3.0, .62, 'mam_l'), (-11.5, 14.1, 2.7, .6, 'mam'), (-10.9, 13.6, 2.4, .5, 'mam_l')):  # the hair of the cheek over the root of the near tusk
        lock(m, (x, (fr(x, z) or -1.2) - .02, z), (-.12, -.42, -1), L, w, .3)
    trapper(14.8, -3.4, .9, 7.2, 0); trapper(18.4, -4.6, .9, 7.6, 1); trapper(21.2, -2.8, .9, 8.2, 2)
    # the ice round it: thick rolls over the hollow, jambs, lumps frozen over its feet and its rump
    F = Field((-34, -10, -5), (34, 8, 39), .65, 9); N = 11; P = [(-24.4 * math.cos(pi * k / N) * (1 + .05 * math.sin(k * 2.3)), 1.4 + .8 * math.sin(k * 1.9), -2 + 34 * math.sin(pi * k / N) ** .62) for k in range(N + 1)]
    F.tube('ice', P, [4.8, 4.0, 3.6, 3.7, 4.2, 3.4, 4.2, 3.6, 4.0, 3.8, 4.6, 5.2], 1, warp=1.0, size=7); F.tube('ice', [(-30, 3, -5), (-29.4, 3, 12), (-23, 3, 27), (0, 3, 35), (23, 3, 27), (29.4, 3, 12), (30, 3, -5)], 4, 2, warp=.8, size=9)
    for x, w, L_ in ((-15, 3, 3.6), (-4, 3.4, 2.6), (8, 4.4, 4.6), (16.6, 3, 8)):
        lip(F, x, -1.8, 29.6 - .032 * x * x, w, 2, q, 3, L_)
    F.ball('ice', (0, 1.6, -1.2), (24, 6, 2.9), 1.4, warp=.5, size=6)  # the dark ice its feet stand in
    for c, r in (((-9.4, -2.4, .4), (3.6, 2.4, 3.4)), ((10.6, -1.4, 1), (2.6, 2.2, 6.6)), ((2.4, -3.0, .2), (3.4, 2, 2.4)), ((-19, -3.4, 0), (4, 3, 4))):
        F.ball('ice', c, r, 1.6, warp=.5, size=4)
    block(F, (-26.6, -2.8, 0), 2.8, 11, (1.2, .3), 601, z0=-5); block(F, (26.4, -2, 0), 3.4, 17, (-1.4, .4), 602, z0=-5); block(F, (25.4, -6.4, 0), 1.8, 4, (-.4, -.4), 603, z0=-5); block(F, (12.4, -5.6, 0), 1.7, 8.6, (.5, .5), 604, z0=-4, k=.5, cap=False); block(F, (9.6, -6, 0), 1.3, 4, (-.4, .2), 605, z0=-4, k=.6, cap=False); drift(F, -15, -6.4, 7, 1.4); drift(F, 7, -6, 8, 1.0); DRIFT[0] = 0
    body(F, 1500, lambda x, y, z: (z > -3) & (y < 4.6) & (z < 37))
    # the last ice before it: a clear sheet with a broken rim, from the left jamb to the rump; the trappers stand outside it
    R = [(-22.6, 1.2), (-23, 12), (-21.4, 21.4), (-17.8, 23.0), (-15, 26.4), (-10.6, 25.0), (-6.4, 27.4), (-1.8, 25.2), (2.6, 25.8), (6.6, 21.8), (10.4, 21.0), (11.2, 16.6), (13.6, 14.8), (12.6, 10.2), (14.0, 6.4), (12.6, 1.2)]; y = lambda x, z: -6.5 + .003 * x * x - .02 * z
    O = [(x, y(x, z), z) for x, z in R]; add('pane', O, [t for t in tessellate_polygon([[Vector((x, z, 0)) for x, z in R]])])
    for i in range(1, len(O) - 3):
        a, b = Vector(O[i]), Vector(O[i + 1]); e = (b - a).normalized(); o = Vector((e.z, 0, -e.x)) * .3; d = Vector((0, .5, 0)); add('ice', [a, b, b - o * .6, a - o, a + d, b + d], [(0, 1, 2, 3), (1, 0, 4, 5)])
    for P, w in (([(12.8, 9), (9.6, 10.4), (8.2, 13.6), (5, 14.8)], .15), ([(9.6, 10.4), (6.6, 8.2), (3.4, 8.8)], .11), ([(-22.8, 6), (-19.4, 4.6), (-17.6, 1.6)], .15)):  # two breaks in it, clear of the head
        W = [Vector((x, y(x, z) - .05, z)) for x, z in P]; tube('ice_l', W, [w] + [w * .8] * (len(W) - 2) + [.02], 3, False, caps=False)


def furbed():
    """a sleeping place, 14 wide: soft hides thrown one over another in a hollow of the snow"""
    for c, r, m, rz, rx in (((-3, 2.8, .4), (4.4, 2.4, 1.6), 'fur', 14, 6), ((3.2, 2.6, .6), (3.8, 2.4, 1.7), 'fur_l', -20, 4), ((-5, -1, .3), (2.5, 3.4, 1.3), 'fur_g', 10, 0), ((5, -1, .3), (2.4, 3.2, 1.2), 'fur', -10, 0), ((.4, -.4, .4), (4.4, 3.0, .7), 'fur_l', 24, 0), ((-1.8, -3.2, .3), (3.6, 2.2, .8), 'fur', -12, 5), ((3, -3.8, .2), (2.8, 2.0, .7), 'fur_g', 20, 5)):
        pelt(c, r, m, rz, rx, n=11, hair=5 if c[1] < 0 else 2)


def bones():
    """clean old bones on the snow: a ribcage, an ibex skull, long bones"""
    q = random.Random(5); W = spline([(-4.6, 1.4, .5), (-2, .6, 1.2), (1.6, .8, 1.0), (4.4, 2.2, .3)], 3); tube('bone', W, .28, 5)
    for k in range(6):
        p = W[1 + k * 1] if k < 9 else W[-1]; h = 2.5 * math.sin((k + 1.5) / 8 * pi)
        for s in (-1, 1):
            tube('bone', [p, p + Vector((.1, s * h * .8, h * .55)), p + Vector((.3, s * h * .95, -.2)), p + Vector((.4, s * h * .5, -p.z - .5))], [.17, .18, .14, .06], 4, caps=False)
    M = at(-1.4, -3.4, .1, rz=-30); ball('bone', (0, .4, .8), (.75, .9, .7), 7, 4, M); box('bone', (0, -.8, .5), (.75, 1.6, .6), M)
    for s in (-1, 1):
        box('hole', (s * .5, -.2, .85), (.3, .34, .32), M); tube('tusk_d', spline([(s * .4, .7, 1.3), (s * 1.0, 1.4, 2.8), (s * 1.7, 3.0, 3.0), (s * 2.0, 4.0, 1.8)], 2), [.32, .3, .26, .22, .16, .1, .02], 4, M=M)
    bones_((3, -2.4, .05), 6, 8, 2.4)


def tracks():
    """prints of a yeti pressed into the snow: a dark sole, a darker heel, five toes; at most .1 high"""
    for k in range(6):
        s = 1 if k % 2 else -1; M = at(s * 2.0 + .5 * math.sin(k), -13 + k * 5.4, 0, rz=s * -9 + 5 * math.sin(k)); w = lambda f, z, m, y=0: add(m, [(math.cos(a) * (1.15 + .32 * math.sin(a)) * f, math.sin(a) * 1.7 * f + y, z) for a in [2 * pi * j / 10 for j in range(10)]], [tuple(range(10))], False, M)
        w(1, .06, 'print'); w(.7, .09, 'print_d', -.12)
        for t in range(4):
            x = -1.15 + t * .76; y = 2.05 + (0, .34, .36, .02)[t]; add('print_d', [(x + math.cos(a) * .36, y + math.sin(a) * (.62 if a < pi else .36), .08) for a in [2 * pi * j / 7 for j in range(7)]], [tuple(range(7))], False, M)


def packden():
    """the pack's great den: old ice bulges out of the wall and hangs over like a breaking wave; under it one great dark mouth, 30 wide and 17 high, with
    the pack's bed of hides in it; a frozen stream falls beside it, and right of the stream a wolf of clear ice howls on a ledge. 78 wide, 40 high"""
    q = random.Random(14); F = Field((-42, -14, -5), (42, 21, 43), .7, 14)
    F.hull('ice', [(x, y, z) for x, y in ((-39, 4), (-32, -3), (-10, -5), (12, -5.4), (32, -3), (39, 4), (35, 19), (-35, 19)) for z in (-6, 14)] + [(x, y, z) for x, y, z in ((-33, 5, 25), (-21, -.6, 31), (-4, -2, 36), (20, -.4, 33), (35, 5, 33), (33, 19, 36), (-6, 19, 38), (-30, 19, 28))], 1, .8, warp=1.4, size=10)
    for x, y, z, w, d in ((-29, -2, 24, 8, 5), (-17, -5, 28, 10, 6.4), (-3, -6.6, 31.4, 10, 6.8), (10, -5.6, 33, 8, 6), (21, -5, 34, 9, 6.6), (32, -1.6, 30, 7, 5)):  # the breaking wave under the ceiling
        F.ball('ice', (x, y + 1.8, z + 2.6), (w, d, 5.4), 2.4, warp=.8, size=6); lip(F, x, y - .6, z - 1.2, w * .72, d * .6, q, 4 if x < 15 else 3, (9, 9, 6, 9, 4, 8)[(-29, -17, -3, 10, 21, 32).index(x)])
    for x, y, z, w, h, d, m in ((-9, -4, .8, 15, 16.6, 19, 'hole'), (23.8, -4.6, 12.6, 13, 18, 12, 'hole')):  # the mouth; the hollow behind the wolf
        F.put(lambda X, Y, Z: (np.sqrt(((X - x) / (w * np.clip(1 - (Y - y) / d * .35, .4, 1.1))) ** 2 + ((Z - z) / (h * np.where(Z > z, 1, .1))) ** 2 + (np.maximum(0, Y - y - d * .55) / (d * .45)) ** 2) - 1) * h * .8, (x - w * 1.15, y - 7, z - h * .2), (x + w * 1.15, y + d, z + h * 1.1), m, .9, warp=.5, size=5, cut=True)
    F.hull('ice', [(x, y, z) for x, y in ((13.6, -5), (17, -9.6), (28, -10.4), (33.6, -5), (32, 2), (15, 2)) for z in (-5, 10.4)] + [(16, -8, 11.4), (31, -8.4, 11.2), (32, 1, 11.6), (15, 1, 11.8)], .9, .5, warp=.7, size=5)  # the ledge
    for x, r in ((9.4, 1.5), (11.6, 2.2)):  # the stream
        F.tube('ice', [(x, -4, 33), (x, -8, 28), (x - .4, -6.6, 20), (x + .4, -7, 11), (x + .2, -8, 4), (x, -10.8, -4)], [r * .8, r, r * .8, r * .9, r * 1.2, r * 2], .7, warp=.3, size=4)
    cleft(F, 10.8, -7.9, 5, 24, .75, 3, .5, 5)
    for x, y, r, h in ((-36, -4.4, 8, 3.4), (-26, -8, 5, 1.8), (9, -10.4, 5, 1), (24, -10.6, 9, 2.6), (37, -3, 7, 4)):
        drift(F, x, y, r, h)
    F.snow((23.4, -5, 11.6), (9.6, 5.4, 2.6), .9); DRIFT[0] = 0
    deep = lambda T, c, n, op, th, near=None: np.where((T == 'hole') & (c[:, 1] < np.where(c[:, 0] > 12, -3, 0)), 'abyss', ice_tone(T, c, n, op, th, near))
    body(F, 2350, lambda x, y, z: (z > -3) & (y < 16) & (abs(x) < 40.5) & (z < 41), deep)
    howler(at(23.4, -6.6, 11.2, rz=6, s=1))
    # the bed: hides heaped up in the middle of the mouth, a ring of old antlers and bones round it
    for k, (dx, dy, dz, rx, ry, rz, m, t, hair) in enumerate(((0, 4.4, 1.6, 11, 4.6, 5.4, 'fur', 0, 0), (-5.6, 1, 1.0, 6, 4, 4.4, 'fur_g', 14, 5), (5.8, .8, 1.0, 6.2, 4, 4.0, 'fur_l', -12, 5), (.2, -.8, 1.5, 6.0, 3.8, 3.0, 'fur', 8, 7), (-4.4, -3.6, .3, 5.2, 2.6, 1.3, 'fur_l', -10, 6), (5, -3.8, .2, 5, 2.4, 1.2, 'fur_g', 12, 6))):
        pelt((-9 + dx, -3.4 + dy, dz), (rx, ry, rz), m, t, 5, 900 + k, 11, .3, hair)
    antlers(at(-20.6, -9.4, .4, rz=24, s=1.25)); antlers(at(4, -10.2, .3, rz=-38, s=1.0)); bones_((-9, -10.6, .1), 6, 21, 5)
    lantern((-22.4, -7.6, 1.4), 1.7)


def howler(M):
    """a wolf of clear ice, howling (it looks to -X), 15 long and 16 high: drawn for its outline"""
    F = Field((-12, -4.6, -1), (12, 4.6, 19), .42, 9); T = lambda P, R, k=.6, **a: F.tube('ice_l', P, R, k, **a)
    T([(-3.4, 0, 8.6), (0, 0, 8.2), (3.8, 0, 8.0)], [2.8, 2.05, 2.0]); F.ball('ice_l', (-3.8, 0, 7.6), (2.7, 2.1, 3.3), .8)  # chest, belly, rump
    T([(-3.0, 0, 9.4), (-4.7, 0, 11.6), (-5.7, 0, 13.6)], [2.8, 2.35, 1.75]); T([(-5.9, 0, 13.8), (-7.0, 0, 14.9), (-8.0, 0, 16.3), (-8.4, 0, 16.9)], [1.7, .95, .72, .4], .35)  # neck and mane, the muzzle to the sky
    T([(-7.0, 0, 13.9), (-8.2, 0, 14.6), (-9.0, 0, 15.2)], [.8, .5, .3], .12)  # the open jaw
    for y in (-.95, .95):
        T([(-4.8, y, 14.6), (-3.5, y * 1.3, 16.0), (-2.5, y * 1.5, 16.9)], [.95, .62, .1], .2)  # ears laid back
    for (x, z), (u, w), r in (((-2.3, 11.8), (-.4, 11.4), .9), ((-1.4, 10.4), (.8, 10.4), .8), ((-5.7, 10.0), (-7.0, 8.4), .9), ((-5.4, 8.2), (-6.4, 6.4), .8), ((-6.2, 11.8), (-7.4, 10.6), .75)):  # tufts of the mane and the chest
        T([(x, 0, z), (u, 0, w)], [r, .08], .25)
    for y, x in ((-1.2, -1.2), (1.2, .9)):  # forelegs, hind legs with the hock
        T([(-3.9 + x * .5, y, 6.6), (-4 + x, y, 3.4), (-4.2 + x, y, .5), (-5.1 + x, y, .2)], [1.4, .85, .66, .62], .35)
        T([(3.8 + x * .4, y, 7.2), (3.2 + x, y, 4.8), (5.2 + x, y, 2.9), (4.7 + x, y, .5), (3.8 + x, y, .2)], [2.0, 1.35, .72, .62, .6], .35)
    T([(5.0, 0, 8.6), (7.2, 0, 7.4), (8.9, 0, 5.2), (9.6, 0, 2.4)], [.8, 1.35, 1.25, .1], .35)  # the tail
    F.snow((1.4, 0, 10.2), (4.6, 2.6, 2), .85)

    def tone(T, c, nn, op, th, near):
        k = near(nn[:, 2] * .9 - nn[:, 0] * .35 + np.clip(op, 0, 1) * .3, 2); return np.where((T == 'snow') & (nn[:, 2] > .3), 'snow', np.where(k > -.02, 'ice_l', 'ice')).astype(object)
    for m, (V, Q, N) in F.mesh(680, None, tone).items():
        k = len(G.setdefault(m, ([], []))[0]); add(m, V, Q, True, M); R = M.to_3x3().normalized(); NR.setdefault(m, {}).update({k + i: R @ Vector(v) for i, v in enumerate(N)})
    for x, z, a, L, w, y in ((-3.6, 14.2, -28, 2.6, .8, -1), (-2.7, 12.8, -36, 3, .9, -1), (-1.6, 11.4, -30, 3, .9, -1), (-6.9, 12.2, -118, 2.6, .8, -.8), (-6.4, 10.2, -122, 3, .9, -1.2), (-5.6, 7.4, -108, 2.4, .8, -1.4), (8.6, 6.4, -30, 2.2, .7, -.6), (9.2, 4.4, -44, 2.4, .7, -.6)):  # locks along the outline: the mane, the chest, the tail
        t = math.radians(a); e = Vector((-math.sin(t), 0, math.cos(t))) * w; p = Vector((x, y, z)); b = p + Vector((math.cos(t) * L, -.1, math.sin(t) * L)); o = Vector((0, -.35, 0))
        add('ice_l', [p + e, p - e, p + (b - p) * .3 + o, b], [(0, 2, 1), (0, 3, 2), (1, 2, 3), (0, 1, 3)], False, M)


def antlers(M):
    """a shed pair of great antlers and a long bone, heaped"""
    for s in (-1, 1):
        A = spline([(s * .5, 0, .4), (s * 2.2, .5, 1.6), (s * 3.4, .8, 3.8), (s * 3.0, .6, 6.4)], 2); tube('bone', A, [.42, .4, .38, .33, .28, .2, .05], 4, M=M)
        for i, d in ((2, (.6, -1.4, 2.2)), (4, (1.8, -.5, 1.5)), (5, (-1.5, -.6, 1.5))):
            tube('bone', [A[i], A[i] + Vector((s * d[0], d[1], d[2]))], [.3, .05], 4, M=M, caps=False)
    tube('bone', [(-2.6, -1.2, .4), (2.8, -.7, .6)], .36, 4, M=M)


def burrow_02():
    """a den under a fallen slab of dark rock: two split boulders carry it, snow on its back, short icicles along its lip; 24 wide, 15 high"""
    F = Field((-15, -10, -4), (15, 11, 18), .5, 52)
    block(F, (-7.6, 1, 0), 4.6, 8.4, (.8, .4), 521, n=6, z0=-5, m='rock', k=.84, soft=.2); block(F, (8, 1.6, 0), 4.0, 6.2, (-.4, .4), 522, n=6, z0=-5, m='rock', k=.86, soft=.2); block(F, (-11.4, -3.4, 0), 2.0, 2.6, (-.3, -.3), 523, z0=-4, m='rock', soft=.2); block(F, (11.2, -3, 0), 1.7, 1.9, (.3, -.3), 524, z0=-4, m='rock', soft=.2)
    F.hull('rock', [(x, y, z) for x, y, z in ((-12, -4.4, 8.2), (-9, -4.8, 11.6), (3, -5.2, 7.0), (4, -5, 10.2), (12.6, -2.6, 5.4), (12, -2, 8.2), (-12.6, 6, 10), (-8, 8, 15), (6, 8, 13), (13, 7, 7), (13, 7, 10.4), (-10, 8, 6), (8, 8, 4))], .4, .2, warp=.45, size=4)
    F.hull('rock', [(x, y, z) for x in (-9, 9) for y, z in ((4, -4), (8, -4), (5, 9), (8, 9))], .5, .3)
    F.put(lambda X, Y, Z: (np.sqrt((X / (4.6 * np.clip(1 - (Y + 4) / 26, .5, 1.1))) ** 2 + ((Z - .3) / np.where(Z > .3, 6.2 - X * .16, .8)) ** 2 + (np.maximum(0, Y - 1) / 5) ** 2) - 1) * 4, (-6, -9, -1), (6, 7, 8), 'hole', .5, warp=.3, size=3, cut=True)
    F.snow((-3, 1.6, 12.6), (10, 7, 4), 1.2); F.snow((9.4, 2, 9), (5, 6, 3), .9); drift(F, -8.6, -5, 5, 1.5); drift(F, 8.6, -4.6, 5, 1.7)
    for x, L in ((-6.4, 1.6), (-3.4, 2.6), (-1.8, 1.2), (2.4, 1.8)):
        F.hang.append(((x, -4.4, 8.6 - .12 * (x + 6)), L, .4, (0, 0)))
    body(F, 500, lambda x, y, z: (z > -2.4) & (y < 7.4), flat=True); wolfbed((0, -4.2, .2), 4.2, 12, ('fur', 'fur_l', 'fur_g'))


def ice_tone(T, c, n, op, th, near=None):
    """deep navy in the crevices, blue on the body, light only on thin ribs and on what looks up (`near` evens the shade out over neighbours)"""
    o = T.copy(); i = T == 'ice'; up = n[:, 2]; u2 = near(up, 2); k = near(np.clip(op, 0, 1) * 1.0 + up * .55 - n[:, 0] * .22 - np.clip(th - .6, 0, .4) * .5, 3)
    s = T == 'snow'; o[s & (up < .05)] = 'ice_d'; o[i] = 'ice_d'; o[i & (k > .86)] = 'ice'; o[i & (k > 1.32)] = 'ice_l'; o[i & (k < .34)] = 'abyss'
    r = T == 'rock'; o[r & (k < .62)] = 'rock_d'; o[(r & (up > .74)) | (r & (up > .55) & (op > 1))] = 'snow'
    if DRIFT[0]:
        o[(c[:, 2] < 2.3) & (u2 > .42) & (i | s | r)] = 'snow'
    g = T == 'glow'; o[g & (op < .17)] = 'glow_h'; o[g & (op > .3)] = 'glow_m'; o[g & (op > .6)] = 'glow_d'; o[g & (op > .86)] = 'ice_d'
    return o


def body(F, tris, keep=None, tone=ice_tone, flat=False, calm=1):
    """puts a Field and its icicles into the model; keep(x, y, z) -> what stays (the rest is inside the rock or under the ground)"""
    for m, (V, Q, N) in F.mesh(tris, (lambda c, n: keep(c[:, 0], c[:, 1], c[:, 2])) if keep else None, tone, flat, calm).items():
        m = MERGE.get(NOW[0], {}).get(m, m); o = len(G.setdefault(m, ([], []))[0]); add(m, V, Q, not flat)
        if N:
            NR.setdefault(m, {}).update({o + i: v for i, v in enumerate(N)})
    for p, L, r, bend in F.hang:
        icicle(p, L, r, 'ice', 5 if L > 8 else 4 if L > 3 else 3, bend, 'ice_l')


def surf(F, x, z=None, y=None):
    """where the field's surface is: from the front (x, z) or from above (x, y)"""
    i = lambda a, v: max(0, min(F.n[a] - 1, int(round((v - F.lo[a]) / F.h))))
    if y is None:
        w = [j for j in range(F.n[1]) if F.D[i(0, x), j, i(2, z)] < 0]; return F.ax[1][w[0]] if w else None
    w = [j for j in range(F.n[2]) if F.D[i(0, x), i(1, y), j] < 0]; return F.ax[2][w[-1]] if w else None


def block(F, c, r, h, lean, seed, n=5, z0=-4, k=.7, m='ice', cap=True, melt=.5, soft=.3):
    """a broken piece of the glacier: a swollen waist, a slanting torn head, snow on it; lean = (x, y) of its head"""
    q = random.Random(seed); ph = q.uniform(0, 6); P = []; t = q.uniform(0, 6.3); A = [ph + 2 * pi * (j + q.uniform(-.3, .3)) / n for j in range(n)]
    for f, g in ((None, 1.12), (q.uniform(.3, .5), 1.1), (1, k)):
        for a in A:
            e = r * g * q.uniform(.78, 1.14); u = f or 0; z = z0 if f is None else h * f * q.uniform(.75, 1.2) if f < 1 else h + math.cos(a - t) * r * q.uniform(.3, .75) - (h * q.uniform(.05, .3) if q.random() < .3 else 0)
            P.append((c[0] + lean[0] * u + math.cos(a) * e, c[1] + lean[1] * u + math.sin(a) * e, c[2] + z))
    F.hull(m, P, melt, soft, warp=.12 * min(2, r) ** .5, size=2.2)
    if cap:
        x, y = c[0] + lean[0], c[1] + lean[1]; z = surf(F, x, y=y)
        if z is not None:
            F.snow((x - math.cos(t) * r * .1, y - math.sin(t) * r * .1, z), (r * .95, r * .95, max(1.2, r * .8)), max(F.h, .4 + r * .12))


def drift(F, x, y, r, h, m='snow', k=1.4):
    DRIFT[0] = 1; F.ball(m, (x, y, -2.6), (r * 1.12, r * .8, h + 2.6), k, warp=.35, size=5)


def lip(F, x, y, z, w, d, q, n, L, m='ice', r=(.5, 1.25)):
    """flowstone that hangs over an edge: thick rolls, icicles of very different length grown out of them"""
    F.ball(m, (x, y, z), (w, d, 1.5 + w * .2), 1.6, warp=.5, size=4)
    for i in range(n):
        u = q.uniform(-.88, .88); l = L * (q.uniform(.18, .5) if q.random() < .6 else q.uniform(.7, 1.1)); rr = min(r[1], r[0] + l * .075) * q.uniform(.8, 1.2)
        p = (x + u * w, y - d * .55 * math.sqrt(1 - u * u) + q.uniform(-.2, .5), z - .8); F.tube(m, [p, (p[0], p[1], z - 2.2 - l * .12)], [rr * 1.5, rr * .8], 1.2); F.hang.append((p, l + 1.6, rr, (q.uniform(-.3, .3), -.2)))


def cleft(F, x, y, z0, z1, w, d, bend, seed):
    """a torn crack in the ice, narrow at its ends, light in its depth"""
    q = random.Random(seed); n = 7; P = [(x + bend * math.sin(i / (n - 1) * 3 + seed) + q.uniform(-.25, .25), y(x, z0 + (z1 - z0) * i / (n - 1)) if callable(y) else y, z0 + (z1 - z0) * i / (n - 1)) for i in range(n)]
    F.tube('glow', P, [max(.12, w * math.sin(pi * (i + .15) / (n - .7)) ** .8 * q.uniform(.6, 1.25)) for i in range(n)], .35, flat=d / w, cut=True)


def hump():
    """old ice worn round by the wolves' backs, 24 wide; snow in its hollows"""
    F = Field((-16, -9, -4), (16, 8, 16), .5, 31)
    for x, y, r in ((-7, 1.4, (6, 5, 7.4)), (2, 2.4, (6.4, 5.4, 12)), (9.4, 1.6, (4.6, 4.4, 6)), (-1.6, -3, (4.4, 3, 3.6))):
        F.ball('ice', (x, y, 0), r, 2.2, warp=.7, size=6)
    F.snow((1.8, 2, 12), (5.4, 4.6, 3), .8); F.snow((-7.4, 1, 7.4), (4.6, 3.8, 2), .8); drift(F, 6, -4, 6, 1.6); drift(F, -9, -3.6, 5, 1.4)
    body(F, 440, lambda x, y, z: (z > -2.6) & (y < 5))


def stone():
    """a tower of dark split rock under snow, 20 wide, 30 high"""
    q = random.Random(77); F = Field((-13, -8, -5), (13, 8, 34), .5, 77)
    for c, r, h, l in (((-5.4, 1, 0), 4.6, 15, (-.8, 0)), ((1, 2.4, 0), 5.2, 30, (1, .8)), ((6.6, 1.4, 0), 4.2, 20, (.8, .4)), ((-1.4, -2.8, 0), 3.4, 8.4, (-.4, -.4)), ((4.6, -3, 0), 2.6, 5, (.4, -.4))):
        block(F, c, r, h, l, int(800 + c[0] * 10), n=6, z0=-6, m='rock', k=.8, soft=.25)
    for x, z in ((1, 20), (6.4, 13), (-4.4, 9)):
        F.hang.append(((x, -2.2, z), 3.4, .5, (0, 0)))
    drift(F, -4, -4.6, 7, 2.2); drift(F, 6, -4.4, 6, 1.6); body(F, 740, lambda x, y, z: (z > -3) & (y < 5.5), flat=True)


def pelt(c, r, m, rz=0, rx=0, seed=None, n=12, drop=0, hair=8):
    """a soft hide thrown over what lies there: a low lobed cushion with a shaggy rim; drop: how far its rim hangs down over an edge"""
    q = random.Random(seed if seed is not None else int(c[0] * 37 + c[1] * 11 + c[2] * 5)); M = at(*c, rz=rz, rx=rx); ph = q.uniform(0, 6); vs = [(0, 0, r[2])]; J = [q.uniform(.86, 1.14) for _ in range(n)]
    for k, h in ((.5, .9), (.92, .5), (1.12, -.3)):
        for j in range(n):
            a = 2 * pi * j / n; w = k * (1 + .13 * math.sin(2 * a + ph) + .07 * math.sin(5 * a + ph)) * (J[j] if k > .9 else 1) * (1 + (.1 if j % 2 else -.1) * (k > 1)) * (1 - .1 * (drop > 0) * (k > 1)); vs.append((math.cos(a) * r[0] * w, math.sin(a) * r[1] * w, r[2] * h * (1 + q.uniform(-.14, .14)) - (drop * (.75 + .5 * (j % 2) + q.uniform(-.2, .2)) if k > 1 else 0)))
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(2) for j in range(n)]
    add(m, vs, F, True, M)
    for k in range(hair):  # combed hair over the rim that looks to the hall
        a = pi * (1.02 + .96 * (k + q.uniform(.2, .8)) / hair); e = .92 if k % 2 else .6; p = M @ Vector((math.cos(a) * r[0] * e, math.sin(a) * r[1] * e, r[2] * (.6 if k % 2 else .88))); d = M.to_3x3() @ Vector((math.cos(a), math.sin(a), -.3 - drop * .5)); lock(m, p, d, min(r[0], r[1]) * q.uniform(.45, .7), .15 * r[0], .5)


# ------------------------------------------------------------------------------------------------------- the Wolf Den
def lock(m, p, d, L, w, droop=.5):
    """a lock of long hair: flat, bent down by its weight, a sharp end"""
    p = Vector(p); d = Vector(d).normalized(); e = d.cross(Vector((0, 1, 0))); e = e.normalized() if e.length > .05 else Vector((1, 0, 0)); o = Vector((0, -.16 * w - .06, 0)); a = p + d * L * .45; b = p + d * L + Vector((0, 0, -droop * L * .3))
    add(m, [p - e * w * .8, p + o, p + e * w * .8, a - e * w, a + o * 1.8, a + e * w, b], [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 6), (4, 5, 6)], True)


def trapper(x, y, z, h, pose):
    """one of the three lost trappers (secret W24): a long coat with a fur hem and a belt, boots, a deep hood lined with fur, a pack with a rolled
    hide; pose 0 leans on his staff, 1 kneels over the lantern, 2 shields his eyes from the light"""
    low = pose == 1; M = at(x, y, z, s=h / 6.4, rz=(-24, 26, -34)[pose]); zt = 3.0 if low else 4.4; lx, ly = ((.3, 0), (.1, -.75), (-.15, .15))[pose]; w = 1.45 if low else 1.12; z0 = .35 if low else 1.0
    path = [(0, .1, z0), (lx * .3, ly * .3, z0 + (zt - z0) * .45), (lx * .7, ly * .7, zt - .5), (lx, ly, zt + .25)]; tube('cloak', path, [w, w * .8, .92, .5], 8, M=M); tube('cloak_l', [(0, .1, z0 - .16), (0, .1, z0 + .2)], w * 1.08, 8, M=M)
    b = Vector(path[1]).lerp(Vector(path[0]), .1); tube('mam_l', [b, b + Vector((0, 0, .28))], w * .9, 8, M=M)
    for s in (-1, 1):
        tube('hole', [(s * .5, .1, z0 + .2), (s * .52, 0, .3)], [.4, .34], 5, M=M); ball('hole', (s * .54, -.3, .22), (.36, .62, .3), 6, 3, M)
    c = Vector((lx * 1.1, ly * 1.15 - .1, zt + .95)); H = M @ at(*c, rx=(4, 26, -14)[pose]); ball('cloak', (0, .1, 0), (.78, .86, .9), 8, 5, H); tube('cloak', [(0, .6, .55), (0, 1.05, .25), (0, 1.2, -.3)], [.45, .3, .05], 5, M=H); ball('hole', (0, -.5, -.05), (.5, .36, .6), 7, 4, H)
    tube('cloak_l', [(math.cos(a) * .56, -.72 + .14 * abs(math.cos(a)), -.03 + math.sin(a) * .68) for a in [k * pi / 4 for k in range(9)]], .19, 4, M=H, caps=False)
    B = M @ at(lx * .7, ly * .55 + 1.15, zt - .75, rx=(0, 16, 0)[pose]); cut([(i * .8, j * .5, k * 1.05) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], B, 'mam_l', 'mam_l', .22); tube('cloak_l', [(-1.05, 0, 1.4), (1.05, 0, 1.4)], .38, 6, M=B)
    A = ((((-1.3, -.75, 3.3), (-1.55, -1.4, 4.0)), ((1.25, -.05, 3.2), (.95, -.65, 2.4))), (((-1.15, -1.5, 2.1), (-.35, -2.05, 1.9)), ((1.25, -1.4, 2.1), (.55, -2.05, 1.7))), (((-1.5, -.55, 4.9), (-.75, -1.25, 5.75)), ((1.25, .15, 3.3), (1.45, -.35, 2.3))))[pose]
    for s, P in zip((-1, 1), A):
        tube('cloak', [(lx + s * .55, ly, zt - .05), *P], [.42, .38, .3], 5, M=M); ball('hole', P[-1], .27, 5, 3, M)
    if pose == 0:
        tube('wood', [(-1.62, -1.5, -.2), (-1.52, -1.42, 7.0)], .12, 4, M=M)
    if pose == 1:
        lantern((.1, -2.6, 0), 1.05, M)


def rift():
    """behind the stacks: the wall of the shaft is split to the open sky, so the highest nest stands against the light; 34 wide, 58 high"""
    q = random.Random(66); F = Field((-22, -6, -6), (22, 8, 60), .75, 66); C = [(-1.6, 12, .4), (-.6, 18, 2.0), (1.0, 23, 5.0), (-.4, 29, 8.0), (.8, 36, 9.6), (.2, 45, 10), (.8, 52, 10.4), (.4, 64, 10.6)]
    for s in (-1, 1):  # both lips of the rift: split blocks, one behind another
        for k, z in enumerate((-6, 5, 16, 26, 36, 46)):
            i = min(range(len(C)), key=lambda j: abs(C[j][1] - z - 6)); x0 = C[i][0] + s * (C[i][2] + q.uniform(-.7, .9)); P = [(x0 + s * dx + q.uniform(-.6, .6), y + q.uniform(-.7, .7), z + dz + q.uniform(-1.4, 1.4)) for dx in (0, 9) for y in (-3 + (k % 2) * 1.4, 7) for dz in (-1.5, 13)]; F.hull('rock' if k < 4 else 'ice', P, .3, .25, warp=.35, size=3.4)
            F.snow((x0 + s * 3, -1.6, z + 12), (5, 4, 3), 1.5)
    F.hull('rock', [(x, y, z) for x in (-9, 9) for y in (-2, 7) for z in (-7, 11)], .4, .3, warp=.5)
    body(F, 900, lambda x, y, z: (z > -4) & (y < 6) & (z < 58), flat=True)
    N = 9
    for m, y, a, b in (('sky_d', 5.4, 10, 32), ('sky', 5.4, 32, 60)):
        add(m, [(x, y, z + 1.6 * math.sin(x * .6)) for z in (a, b) for x in [-15 + 30 * i / N for i in range(N + 1)]], [(i, i + 1, N + 2 + i, N + 1 + i) for i in range(N)])


def wolfbed(c, r, seed,  M=('fur', 'fur_l', 'fur_g')):
    """soft hides one over another in a burrow, spilling over its sill; c = the middle of the sill, r = half width"""
    q = random.Random(seed); x, y, z = c; h = .5 + .07 * r
    for k, (dx, dy, dz, f, g, rx) in enumerate(((0, 5.0, 1.0, .85, .5, 0), (-.45, 2.6, .7, .6, .42, 6), (.42, 2.2, .7, .62, .4, 6), (-.2, -.3, .35, .62, .34, 14), (.5, -.7, .15, .44, .3, 16))):
        if r > 4 or k in (0, 1, 4):
            pelt((x + dx * r, y + dy, z + dz), (r * f, 1 + r * g, h), M[k % 3], q.uniform(-24, 24), rx, seed * 7 + k, 10, .5, (0, 0, 3, 6, 6)[k])


def ground(name):
    """flat things made for their place in the cave (x, -z, height of the floor in the game's studs; from ground.json, see ground.py):
    broken floes and tongues of snow along the shore of the ice, so the steps of the terrain do not show; the trodden way to the throne"""
    D = json.load(open(os.path.join(HERE, 'ground.json'))); q = random.Random(len(name)); H = D['height']; st = D['step']; half = D['half']
    def z(x, y):
        v = [H.get(f'{int(round((x + dx + half) / st))},{int(round((-y + dy + half) / st))}') for dx, dy in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2))]; return next((w for w in v if w is not None), None)
    def plate(m, c, rx, ry, rot, up, n=9, edge=None, jag=.22):
        O = [2 * pi * (k + q.uniform(-.3, .3)) / n for k in range(n)]; P = []
        for a in O:
            k = q.uniform(1 - jag, 1 + jag); x, y = math.cos(a) * rx * k, math.sin(a) * ry * k; P.append((c[0] + x * math.cos(rot) - y * math.sin(rot), c[1] + x * math.sin(rot) + y * math.cos(rot)))
        zs = [z(*p) for p in P]; h = z(*c)
        if h is None or any(v is None for v in zs) or max(zs) - min(zs) > 1.4:
            return
        T = [(x, y, v + up) for (x, y), v in zip(P, zs)]; B = [(c[0] + (x - c[0]) * 1.1, c[1] + (y - c[1]) * 1.1, v - .35) for (x, y), v in zip(P, zs)]
        add(m, [(*c, h + up * 1.25)] + T, [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)], m == 'snow'); add(edge or m, T + B, [(n + j, n + (j + 1) % n, (j + 1) % n, j) for j in range(n)], m == 'snow')
    if name == 'path':
        L = [Vector(p) for p in D['path']]; d = 0
        for i in range(len(L) - 1):  # trodden snow: overlapping flat patches of two shades, narrow and wide
            a, b = L[i], L[i + 1]; t = (b - a); r = math.atan2(t.y, t.x)
            plate('print' if i % 2 else 'way', a.lerp(b, .5) + Vector((q.uniform(-.8, .8), q.uniform(-.8, .8))), t.length * .72, q.uniform(2.6, 4.2), r, .05 + .015 * (i % 3), 11)
        return
    for L in D[name]:  # shore lines, water ice on their left
        P = [Vector(p) for p in L]; s = 0
        for i in range(0, len(P) - 1):
            a, b = P[i], P[i + 1]; t = (b - a); u = t.normalized(); nrm = Vector((-u.y, u.x)); r = math.atan2(u.y, u.x); c = a.lerp(b, .5)
            plate('snow', c - nrm * q.uniform(.6, 1.8), t.length * q.uniform(.62, .85), q.uniform(1.7, 3.0), r + q.uniform(-.25, .25), q.uniform(.16, .3), 7)  # the snow bank
            if q.random() < .8:
                plate('ice', c + nrm * q.uniform(1.6, 3.6), q.uniform(1.4, 3.0), q.uniform(1.0, 2.0), r + q.uniform(-.7, .7), q.uniform(.12, .26), q.choice((5, 6, 7)), 'ice_l')
            if q.random() < .5:
                plate('ice_d', c + nrm * q.uniform(4, 7.5), q.uniform(1.0, 2.6), q.uniform(.9, 1.7), q.uniform(0, 3), q.uniform(.08, .16), q.choice((5, 6)), 'ice_l')


# -------------------------------------------------------------------------------------- R09: the other side of the rooms
def boatden():
    """where the king's young sleep: a river boat the glacier swallowed and brought here, her stern still in the lit ice; the king tore a door into
    her side, there are hides and a lantern in her, the old sail is a roof over them. 42 wide, 27 high"""
    q = random.Random(31); L = 17.5; B = at(1.6, -1.0, 1.1, rz=-5, ry=-8, rx=-9)  # the bow (+X) up, her side leans back
    beam = lambda t: 5.6 * max(0, 1 - abs(t) ** 2.5) ** .72 + .12; top = lambda t: 7.0 + 4.6 * abs(t) ** 2.4; keel = lambda t: .2 + 3.4 * abs(t) ** 4.5
    def P(t, v, s, o=0):
        a = v * pi / 2; return Vector((t * L * (1 + .04 * v), s * (beam(t) * math.sin(a) ** .85 + o), keel(t) + (top(t) - keel(t)) * (1 - math.cos(a)) ** .9))
    n, k = 16, 5; gap = {(i, j) for i, js in ((7, (1, 2)), (8, (0, 1, 2, 3)), (9, (0, 1, 2, 3)), (10, (0, 1, 2, 3)), (11, (1, 2))) for j in js}  # the door
    T = [-1 + 2 * i / n for i in range(n + 1)]
    for s in (-1, 1):
        for j in range(k):
            for i in range(n):
                if s < 0 and (i, j) in gap:
                    continue
                m = 'wood_d' if (j + (i > 9) * (j == 3)) % 2 else 'wood'; a, b = T[i], T[i + 1]; v0, v1 = j / k, (j + 1) / k; O = [P(a, v0, s, .34), P(b, v0, s, .34), P(b, v1, s, .04), P(a, v1, s, .04)]; e0 = 1 if s < 0 else -1
                add(m, O + [P(a, v0, s, 0), P(b, v0, s, 0)], [f[::e0] for f in ((0, 1, 2, 3), (4, 5, 1, 0))], False, B)
        inner = [P(t, v / 3, s, -.25) for v in range(4) for t in T[1:-1]]; w = n - 1  # her inside
        add('wood_d', inner, [(v * w + i, v * w + i + 1, (v + 1) * w + i + 1, (v + 1) * w + i)[::-e0] for v in range(3) for i in range(w - 1) if s > 0 or not (6 <= i <= 10)], False, B)
        tube('wood', [B @ P(t, 1, s, .1) + Vector((0, 0, .1)) for t in T], .42, 5, False)  # the gunwale
    for i, z0, z1 in ((7, .2, .62), (12, .2, .66)):  # torn planks round the door, bent out
        for j in range(3):
            v = z0 + (z1 - z0) * j / 2; p = P(T[i], v, -1, .2); d = 1 if i == 7 else -1; e = p + Vector((d * q.uniform(1.2, 2.2), -q.uniform(.7, 1.5), q.uniform(-.2, .5))); add('wood', [p + Vector((0, 0, -.6)), p + Vector((0, 0, .6)), e, p + Vector((0, .4, 0))], [(0, 1, 2)[::-d], (1, 3, 2)[::-d], (3, 0, 2)[::-d]], False, B)
    tube('wood', [B @ Vector(p) for p in spline([(15.4, 0, 1.6), (17.8, 0, 6), (18.8, 0, 12), (20.2, 0, 16.4), (22.6, 0, 17.6), (23.4, 0, 15.6), (22.2, 0, 14.8)], 2)], [.8, .85, .85, .8, .75, .7, .62, .55, .5, .45, .4, .36, .2], 6, False)
    tube('wood_d', [B @ Vector((x, 0, .1 + 3.4 * abs(x / L) ** 4.5)) for x in (-15, -8, 0, 8, 15.6)], .6, 5, False)
    mast = [Vector((-1.4, .4, 1)), Vector((-1.8, .6, 10)), Vector((-2.6, .8, 18.6))]; tube('wood', [B @ p for p in mast], [.85, .75, .62], 7, False)
    for a in range(4):
        hull('wood', [B @ (mast[2] + Vector((math.cos(a * 1.57 + g) * .55, math.sin(a * 1.57 + g) * .55, -.4))) for g in (0, .9, 1.5)] + [B @ (mast[2] + Vector((math.cos(a * 1.57 + .7) * .4, math.sin(a * 1.57 + .7) * .4, (1.8, .7, 2.4, 1.1)[a])))])
    # the sail: from the mast down over the stern, thrown over the gunwale; pale and ochre strips, its hem torn
    for s, st in ((-1, 6), (1, 3)):
        for i in range(st):
            vs = []
            for u in (i / st, (i + 1) / st):
                t = .1 - .84 * u; e = P(t, 1, s, .75) + Vector((0, 0, .75)); hem = q.uniform(1.2, 3.2); h = Vector((-2.4 - 13.4 * u, .6, 17.4 - 3.4 * u - 2.4 * math.sin(u * pi)))
                vs += [B @ p for p in (h, h.lerp(e, .5) + Vector((0, 0, -.8)), e, P(t, .86, s, .9 + .05 * hem) + Vector((0, 0, .9 - hem * .5)))]
            add('canvas' if i % 2 == 0 else 'fur_l', vs, [(j, j + 1, 5 + j, 4 + j) for j in range(3)], False)
    tube('wood_d', [B @ Vector((3.8, .4, 7)), mast and B @ Vector((-2.2, .7, 15.6))], .14, 3)
    # hides: heaped in her, out over the sill of the door and over her side
    for c, r, m, rz, rx, dr, h in (((2.0, -1.0, 2.6), (6.4, 3.4, 2.2), 'fur', 0, 0, 0, 4), ((2.6, -5.6, 1.6), (4.6, 2.6, .9), 'fur_l', -6, 14, .8, 8), ((-.8, -7.6, .3), (3.4, 2.0, .7), 'fur', 14, 6, .1, 6), ((10.6, -2.4, 10.4), (3.4, 3.0, .8), 'fur', -4, 12, 2.6, 8), ((7.0, -.6, 9.4), (3.0, 3.2, .8), 'fur_l', 8, 6, 1.0, 5)):
        pelt(c, r, m, rz, rx, 40 + int(c[0] * 3), 10, dr, h)
    e = B @ Vector((22.2, 0, 14.8)); tube('fur_l', [e + Vector((0, 0, .2)), e + Vector((0, 0, -1.6))], .1, 3); lantern(e + Vector((0, 0, -4.9)), 1.7); lantern((5.8, -3.2, 3.1), 1.3)
    for p, d in (((9.6, -6.6, 0), (3.6, 3.4, 11)), ((12.2, -6.4, 0), (3.0, 2.8, 12.4))):  # two oars lean on her
        p, d = Vector(p), Vector(d); tube('wood', [p - d * .05, p + d * 1.12], .24, 4); u = d.normalized(); w = Vector((1, .1, 0)); add('wood_d', [p + d * 1.1 - w * .3, p + d * 1.1 + w * .3, p + d * 1.45 + w * .9, p + d * 1.72, p + d * 1.45 - w * .9], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)])
    for x, y, r in ((13.6, -7.6, 1.5), (16.2, -7.0, 1.2), (15.0, -7.4, 1.0)):  # their snow balls
        ball('snow', (x, y, r * .7 + (1.9 if r == 1.0 else 0)), r, 7, 4)
    # the ice that holds her stern
    F = Field((-25, -12, -5), (25, 14, 30), .55, 31)
    for x, y, r, h, l, sd in ((-19.8, 1.4, 4.6, 16, -2.4, 1), (-14, 3.4, 5.4, 23.5, -1.4, 2), (-6.6, 11, 4.8, 21, .6, 3), (1.8, 11.4, 4.8, 16.6, 1.4, 4), (9.8, 11, 4.6, 19.6, 2.2, 5), (17.2, 8.4, 4.0, 11.4, 2.6, 6)):
        block(F, (x, y, 0), r, h, (l, -1.2 if sd < 3 else -3.4), 660 + sd, n=5, k=.74, z0=-5, soft=.16)
    block(F, (-17.6, -4.6, 0), 4.2, 12.4, (-.6, .8), 671, n=6, k=.8); block(F, (-11.4, -6.4, 0), 3.0, 5.2, (.6, .4), 672, n=5, k=.8); block(F, (-21.6, -5.6, 0), 2.4, 5, (-.6, .2), 673)
    F.ball('ice', (-14, 0, 2), (6.6, 6, 7.4), 1.6, warp=.5, size=4); F.ball('ice', (0, .6, -1.8), (17, 6.6, 2.6), .8, warp=.6, size=5)
    for x, y, z0, z1, w, b in ((-14.6, -5.0, 1.6, 11, .8, .5), (-19.6, -3.2, 4, 14.4, .7, -.4), (-12.8, -1.8, 11, 22, 1.05, .6), (-5.8, lambda x, z: 6.6 - (z - 10) * .16, 12, 20, .85, -.5), (10.8, lambda x, z: 6.8 - (z - 10) * .17, 9.5, 18.4, .95, .5), (15.4, 4.2, 2.6, 9.4, .75, .5)):
        cleft(F, x, y, z0, z1, w, 3.8, b, int(x * 3 + 90))
    drift(F, -3, -7.4, 7, 1.0); drift(F, 14, -6, 7, 1.5); drift(F, -18, -8, 7, 1.6); DRIFT[0] = 0
    body(F, 930, lambda x, y, z: (z > -2.6) & (y < 11), flat=True)


def roost():
    """the harpies' tree: an old pine an avalanche threw into the cave; it leans on a rock, two nests sit in it, one roofed with the cloth of a tent,
    and on its broken boughs hangs what they stole from the climbers. 40 wide, 36 high"""
    q = random.Random(12); T = spline([(-14, 1.6, 5.6), (-9.6, 1.0, 7.0), (-3.4, .4, 9.8), (2.8, .4, 14.0), (7.6, -.4, 18.6), (10.4, -1.6, 23.4), (11.6, -2.8, 28.6)], 3); n = len(T)
    R = [2.7 * (1 - i / (n - 1)) ** .72 + .42 + .24 * math.sin(i * 1.9) for i in range(n)]
    N = 6; vs = []  # the trunk: furrowed bark, a strip where it is stripped to the pale wood
    for i, p in enumerate(T):
        t = (T[min(i + 1, n - 1)] - T[max(i - 1, 0)]).normalized(); u = Vector((0, -1, 0)) - t * t.dot(Vector((0, -1, 0))); u.normalize(); w = t.cross(u)
        vs += [p + (u * math.cos(2 * pi * j / N + i * .16) + w * math.sin(2 * pi * j / N + i * .16)) * R[i] * (1.12 if j % 2 else .9) * q.uniform(.92, 1.08) for j in range(N)]
    for i in range(n - 1):
        for j in range(N):
            a, b = i * N + j, i * N + (j + 1) % N; f = (a, b, b + N, a + N); m = 'wood' if (j == 5 and 3 < i < 12) or (j == 0 and 3 < i < 9) or (j == 1 and 6 < i < 15) else 'wood_d'; k = f; add(m, [vs[v] for v in k], [(0, 1, 2, 3)], False)
    hull('wood', [T[-1] + Vector((math.cos(a) * .45, math.sin(a) * .45, -.5)) for a in (0, 2, 4)] + [T[-1] + Vector((.5, 0, 2.6)), T[-1] + Vector((-.4, 0, 1.2))])
    C = T[0]; ax = Vector((-.62, -.74, -.1)).normalized(); e1 = ax.cross(Vector((0, 0, 1))).normalized(); e2 = e1.cross(ax)  # the root plate, torn out of the ground
    for k in range(9):
        a = 2 * pi * k / 9 + q.uniform(-.2, .2); u = e1 * math.sin(a) + e2 * math.cos(a); l = q.uniform(5.2, 9.0) * (.7 if u.z < -.4 else 1); o = Vector((0, 0, q.uniform(-1.6, 1.6)))
        W = spline([C - ax * .6, C + ax * 1.4 + u * 2.4, C + ax * 2.2 + u * l * .6 + o * .5, C + ax * q.uniform(1, 3.4) + u * l + o], 2); tube('wood_d' if k % 3 else 'wood', W, [1.5, 1.25, .95, .7, .48, .28, .05], 4, False, caps=False)
        if k % 2 == 0:
            tube('wood_d', [W[3], W[3] + u * 1.4 + ax * 1.6 + o * .6, W[3] + u * 2.6 + ax * 2.0 + o], [.42, .26, .04], 4, False, caps=False)
    hull('rock_d', [C + ax * q.uniform(-.2, 1.6) + (e1 * math.sin(a) + e2 * math.cos(a)) * q.uniform(2.6, 4.2) for a in [2 * pi * k / 9 for k in range(9)]] + [C + ax * 2.4])  # earth held in it
    def bough(i, d, l, r, bend, twigs):  # a broken bough of the trunk; -> its points
        p = T[i]; d = Vector(d).normalized(); W = spline([p, p + d * l * .4, p + d * l * .72 + Vector(bend) * .5, p + d * l + Vector(bend)], 2); k = len(W); tube('wood_d', W, [r * (1 - .86 * j / (k - 1)) for j in range(k)], 4, False, caps=False)
        for j, e, L_ in twigs:
            e = Vector(e).normalized(); tube('wood_d', [W[j], W[j] + e * L_ * .55 + Vector((0, 0, .2)), W[j] + e * L_], [r * .42, r * .26, .03], 3, False, caps=False)
        return W
    A = bough(6, (-.45, -.25, 1), 15, 1.25, (-2.4, 0, 2), ((3, (-1, -.2, .3), 5.6), (4, (.9, -.3, .8), 5), (5, (-.6, 0, 1), 3.6), (2, (.6, -.8, .3), 3)))
    bough(3, (-.3, -.3, 1), 10.5, 1.05, (-1.4, 0, .6), ((3, (-1, -.2, .6), 4), (4, (.8, -.2, .9), 3.4)))
    D = bough(10, (.35, -.8, .1), 8.5, .95, (3.0, -.4, .4), ((3, (.2, -.6, 1), 3.4), (4, (1, -.1, -.4), 3)))
    E_ = bough(14, (-1, -.3, .5), 9, .95, (-1.6, 0, 2.6), ((3, (-.6, -.3, -.5), 3.4), (2, (-.3, -.2, 1), 3.0), (5, (-1, 0, .1), 3)))
    bough(15, (1, -.2, .5), 8, .85, (1.4, 0, 1.6), ((3, (.8, -.2, -.2), 3),)); bough(17, (.5, -.2, 1), 5.4, .6, (1, 0, .4), ((3, (-.4, 0, 1), 2),)); bough(18, (-1, -.1, .5), 5, .5, (-.6, 0, .8), ((3, (-.3, 0, 1), 2),))
    # the rock it leans on, boulders over its root, the snow the avalanche brought
    F = Field((-22, -11, -5), (23, 12, 26), .56, 12)
    for c, r, h, l in (((11, 4.4, 0), 6, 15.6, (-.8, .2)), ((17, 4.4, 0), 4.6, 10.6, (.6, .2)), ((4.8, 6.4, 0), 4.6, 11.6, (-.4, .4)), ((8.4, .4, 0), 3.6, 6.4, (-.2, -.2)), ((-11, 5, 0), 4.6, 5, (-.4, .4)), ((-7.4, -3.6, 0), 2.4, 3.4, (.3, -.2))):
        block(F, c, r, h, l, int(1000 + c[0] * 10), n=6, z0=-6, m='rock', k=.84, soft=.2)
    drift(F, -8, -1, 8, 2.2); drift(F, 2, -2, 9, 2.0); drift(F, 14, -4, 8, 1.8); F.hang += [((x, y, z), l, .4, (0, 0)) for x, y, z, l in ((9.6, -.2, 11.4, 3), (15.8, .6, 7.4, 2.6))]
    body(F, 580, lambda x, y, z: (z > -3) & (y < 9), flat=True)
    # the nests
    a = T[9]; nest(at(a.x - 1.0, a.y - 1.2, a.z + 1.5, rz=30), 6.2, 4, 3, 1.4, .55); b = E_[4]; nest(at(b.x + 1.0, b.y, b.z + .4, rz=100, rx=4), 4.2, 7, 2, .8, .6)
    # snow along the trunk
    for i, r in ((2, 1.6), (4, 1.7), (13, 1.2)):
        M = at(*(T[i] + Vector((0, -.1, R[i] * .82))), ry=-math.degrees(math.atan2(T[i + 1].z - T[i].z, T[i + 1].x - T[i].x))); ball('snow', (0, 0, 0), (3.0, r, .7), 8, 3, M)
    # the loot: the tent's cloth over the lower bough, a coil of rope, a lantern that still burns
    W = A; p, r_ = W[4], W[6]
    sheet('canvas', lambda u, v: p.lerp(r_, u) + Vector((-.6 - 3.6 * v * (1 - .3 * u) + .5 * math.sin(v * 7), -.5 - .8 * v + .5 * math.sin(u * 5 + v * 4), .3 - 8.6 * v * (1 - .32 * math.sin(u * 5.2 + .6)) + 2 * v * v)), 5, 5, False)
    c = D[-2]; tube('wood', [c + Vector((0, 0, .3)), c + Vector((.1, 0, -5.4))], .16, 3); lantern(c + Vector((.1, 0, -9.4)), 2.1)
    c = T[5] + Vector((.4, -R[5] - .1, -.6))
    for k in range(2):
        tube('wood', [c + Vector((math.cos(t) * (1.5 + .14 * k) + .3 * k, -.2 * k + .1 * math.sin(t * 2), -1.9 + math.sin(t) * (2.1 + .12 * k))) for t in [2 * pi * j / 9 for j in range(10)]], .17, 3, False, caps=False)


MODELS = {k: globals()[k] for k in 'fall_great fall_left fall_right arch column shards hump stone bankdrift'.split()}
MODELS |= {f'icicles_0{v + 1}': (lambda v=v: icicles(v)) for v in (0, 1)} | {f'serac_0{v}': (lambda v=v: serac(v)) for v in (1, 2)} | {f'floe_0{v + 1}': (lambda v=v: floe(v)) for v in (0, 1, 2)}
MODELS |= {f'curtain_0{v}': (lambda v=v: curtain(v)) for v in (1, 2)}
MODELS |= {f'ground_{k}': (lambda k=k: ground(k)) for k in ('lake', 'brook', 'pond', 'path')}
MODELS |= {k: globals()[k] for k in 'camp fangs door icehole needles crag bivouac shaft rift throne mammoth furbed bones tracks packden burrow_02 boatden roost'.split()}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


ROUGH = {'Ice': .3, 'Glass': .1, 'Metal': .45, 'Snow': 1}


def export(name):
    pre = f'cave_grotto_{name}' if name[-1].isdigit() else f'cave_grotto_{name}_01'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NR.clear(); DRIFT[0] = 0; NOW[0] = name; MODELS[name](); total = big = 0
    if EYES:
        seen.turn_out(G); seen.cull(G, NR, pre, EYES, C)
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], [f for f, _ in F])
        me.polygons.foreach_set('use_smooth', [s for _, s in F]); me.validate(); me.update()
        mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = ROUGH.get(d[1], .9)
        if len(d) > 2 and d[2]:
            p.inputs['Emission Color'].default_value = col; p.inputs['Emission Strength'].default_value = d[2]
        if len(d) > 3:
            p.inputs['Alpha'].default_value = d[3]; mt.surface_render_method = 'BLENDED'
        if m in NR:
            me.normals_split_custom_set_from_vertices([NR[m].get(i, (0, 0, 0)) for i in range(len(V))])
        me.materials.append(mt); n = sum(len(f.vertices) - 2 for f in me.polygons); total += n; big = max(big, n)
        for v in V:
            lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(f'{pre}_{m}__{d[1]}', me))
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, pre + '.glb'), export_format='GLB', export_yup=True, export_texcoords=False)
    print(f'MODEL {name}: {total} tris, {len(G)} parts, biggest {big}, {[round(v, 1) for v in lo]} .. {[round(v, 1) for v in hi]}')


EYES = None
if '--seen' in sys.argv:
    i = sys.argv.index('--seen'); EYES = seen.Eyes(sys.argv[i + 1]); del sys.argv[i:i + 2]
for name in (sys.argv[1].split(',') if len(sys.argv) > 1 else MODELS):
    export(name)
