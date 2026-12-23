"""Ice Grotto (frostpeak_grotto), team models v01: python3 build.py [name,name]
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
pi = math.pi
# colour: hex, Roblox material, glow (Neon), alpha
C = {
    'abyss': ('#0E2A45', 'Ice'), 'ice_d': ('#1D4C70', 'Ice'), 'ice': ('#2C6F90', 'Ice'), 'ice_l': ('#76B4CE', 'Ice'),
    'glow': ('#19AFC6', 'Neon', 1.15), 'glow_h': ('#4FE0E6', 'Neon', 1.25), 'glow_m': ('#1A8CA6', 'Neon', 1.0), 'glow_d': ('#125F80', 'Neon', .8), 'shade': ('#0B2638', 'SmoothPlastic'), 'glow_n': ('#0E3D5C', 'Neon', .8), 'mam': ('#382E30', 'Fabric'), 'mam_d': ('#191A24', 'Fabric'), 'mam_l': ('#6E5442', 'Fabric'), 'cloak': ('#26262F', 'Fabric'), 'cloak_l': ('#4B4440', 'Fabric'),
    'snow': ('#BCCBDC', 'Snow'), 'way': ('#7E93AC', 'Snow'), 'print_d': ('#40536E', 'Snow'), 'print': ('#5F7694', 'Snow'), 'rock': ('#343D52', 'Slate'), 'rock_d': ('#1D2433', 'Basalt'),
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
    'icicles_01': {'abyss': 'ice_d'}, 'icicles_02': {'abyss': 'ice_d'}, 'column': {'snow': 'ice_l', 'abyss': 'ice_d'}, 'curtain': {'snow': 'ice_l', 'abyss': 'ice_d'},
    'serac_01': {'abyss': 'ice_d', 'ice_l': 'ice'}, 'serac_02': {'abyss': 'ice_d', 'ice_l': 'ice'}, 'hump': {'abyss': 'ice_d', 'ice_l': 'ice'}, 'shards': {'abyss': 'ice_d', 'ice_l': 'ice'},
    'stone': {'ice': 'ice_l', 'ice_d': 'ice_l', 'abyss': 'rock_d'}, 'door': {'abyss': 'ice_d'}, 'fangs': {}, 'arch': {},
    'camp': {'wood_d': 'wood', 'fur_d': 'fur', 'rope': 'fur_l', 'rock': 'iron', 'lamp': 'fire', 'canvas_d': 'canvas'},
    'icehole': {'wood_d': 'wood', 'crate': 'wood', 'rope': 'fur', 'fur_l': 'fur', 'fish_d': 'iron', 'ice_d': 'ice'}, 'needles': {'wood_d': 'wood', 'egg': 'feather_l', 'iron': 'rock_d', 'ice': 'ice_l', 'ice_d': 'ice_l', 'abyss': 'rock_d'},
    'crag': {'wood_d': 'wood', 'egg': 'feather_l', 'ice': 'ice_l', 'ice_d': 'ice_l', 'abyss': 'rock_d', 'feather': 'rock_d'}, 'bivouac': {'wood_d': 'wood', 'fur': 'canvas_d', 'fur_l': 'rope', 'iron': 'rock_d', 'ice': 'ice_l', 'ice_d': 'ice_l', 'abyss': 'rock_d'},
    'throne': {'abyss': 'ice_d', 'glow_m': 'glow', 'glow_d': 'glow'}, 'mammoth': {'iron': 'cloak', 'glow': 'glow'}, 'rift': {'ice_l': 'ice', 'ice_d': 'ice', 'abyss': 'rock_d'}, 'shaft': {}, 'bones': {'hole': 'tusk_d'}, 'furbed': {'fur_d': 'fur'}, 'packden': {'glow_m': 'glow', 'glow_d': 'glow', 'bone': 'fur_l'}, 'burrow': {'fur_d': 'fur_g', 'abyss': 'hole'},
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


def top(x, y):
    """the highest surface built so far over (x, y) of the model: nothing placed on it hangs free"""
    best = None
    for V, F in G.values():
        for f, _ in F:
            for k in range(1, len(f) - 1):
                a, b, c = V[f[0]], V[f[k]], V[f[k + 1]]; d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y)
                if abs(d) < 1e-9:
                    continue
                u = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d; v = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d
                if u >= 0 and v >= 0 and u + v <= 1:
                    z = u * a.z + v * b.z + (1 - u - v) * c.z; best = z if best is None else max(best, z)
    return best


def log(m, a, b, r, seed, n=6, inner='bark_l'):
    """a snapped trunk from a to b, slightly bent, its far end torn into splinters"""
    q = random.Random(seed); a, b = Vector(a), Vector(b); d = b - a; L = d.length; t = d / L; e = t.orthogonal().normalized(); w = t.cross(e)
    tube(m, [a, a + d * .5 + e * q.uniform(-.5, .5), b], [r * .9, r * 1.08, r * .82], n)
    for k in range(4):
        g = 2 * pi * k / 4 + q.uniform(-.4, .4); o = (e * math.cos(g) + w * math.sin(g)) * r * .45
        c = b + o - t * .2; h = q.uniform(.7, 1.9); z = (t + o * .16).normalized()
        add(inner, [c + (e * math.cos(g + j) + w * math.sin(g + j)) * r * .5 for j in (0, 2.1, 4.2)] + [c + z * h], [(0, 1, 3), (1, 2, 3), (2, 0, 3)])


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


def carve(m, inner, body, cuts, M=None):
    """the mesh `body` with ellipsoids (centre, radii, turn) cut out; the walls of the hollows in the colour `inner`"""
    def obj(V, F):
        b = bmesh.new(); vs = [b.verts.new(v) for v in V]
        for f in F:
            b.faces.new([vs[i] for i in f])
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free()
        o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); return o
    o = obj(*body); L = []; I = []
    for c, r, t in cuts:
        T = at(*c, *t); V = []; ks = 8
        for b in (.45, 1.1, pi - 1.1, pi - .45):
            V += [T @ Vector((math.cos(a) * math.sin(b) * r[0], math.sin(a) * math.sin(b) * r[1], math.cos(b) * r[2])) for a in [2 * pi * k / ks for k in range(ks)]]
        F = [(i * ks + j, i * ks + (j + 1) % ks, (i + 1) * ks + (j + 1) % ks, (i + 1) * ks + j) for i in range(3) for j in range(ks)] + [tuple(range(ks)), tuple(range(3 * ks, 4 * ks))]
        q = obj(V, F); d = o.modifiers.new('b', 'BOOLEAN'); d.operation = 'DIFFERENCE'; d.solver = 'EXACT'; d.object = q; L.append(q); I.append((T.inverted(), r))
    bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = [v.co.copy() for v in me.vertices]
    ins = lambda p: any(sum(((T @ p)[i] / r[i]) ** 2 for i in range(3)) < 1.03 for T, r in I)
    A, B = [], []
    for f in me.polygons:
        (B if ins(f.center) and all(ins(V[i]) for i in f.vertices) else A).append(tuple(f.vertices))
    for t, F in ((m, A), (inner, B)):
        use = sorted({i for f in F for i in f}); n = {v: i for i, v in enumerate(use)}; add(t, [V[i] for i in use], [tuple(n[i] for i in f) for f in F], False, M)
    for q in [o] + L:
        bpy.data.objects.remove(q)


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


def shard(c, r, h, lean, seed, body='facet', snow='snow', n=5, w=.2, z0=-3, k=.72):
    """a broken piece of the glacier standing on the ground: a swollen waist, a slanting torn head; lean = (x, y) of its head"""
    q = random.Random(seed); body = 'facet'; ph = q.uniform(0, 6); P = []; t = q.uniform(0, 6.3); w = min(w, .2) * (1 if r > 1.6 else .7)
    A = [ph + 2 * pi * (j + q.uniform(-.3, .3)) / n for j in range(n)]
    for f, g in ((None, 1), (q.uniform(.3, .5), 1.1), (1, k)):
        for a in A:
            e = r * g * q.uniform(.78, 1.14); u = 0 if f is None else f
            z = z0 if f is None else h * f * q.uniform(.75, 1.2) if f < 1 else h + math.cos(a - t) * r * q.uniform(.3, .8) - (h * q.uniform(.05, .3) if q.random() < .3 else 0)
            P.append((c[0] + lean[0] * u + math.cos(a) * e, c[1] + lean[1] * u + math.sin(a) * e, c[2] + z))
    cut(P, None, body, 'ice_l', w, snow)


def icicle(p, L, r, m='ice', n=5, bend=(0, 0), tip=None):
    """hangs from p (its root goes 1.2 r up into what holds it), swollen rings, a sharp tip (in the colour `tip`)"""
    x, y, z = p; ph = (x * 7 + y * 3) % 6; vs = []; T = ((-1.2 * r / L, 1.3), (.06, 1.0), (.3, .7), (.62, .4), (1, .0)); q = random.Random(int(x * 91 + z * 17)); w = [q.uniform(.85, 1.15) for _ in T]
    for (t, k), f in zip(T[:-1], w):
        vs += [(x + bend[0] * t * t + math.cos(ph + 2 * pi * j / n) * r * k * f, y + bend[1] * t * t + math.sin(ph + 2 * pi * j / n) * r * k * f, z - t * L) for j in range(n)]
    vs.append((x + bend[0], y + bend[1], z - L)); k = len(T) - 1; F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k - 1) for j in range(n)] + [((k - 1) * n + j, k * n, (k - 1) * n + (j + 1) % n) for j in range(n)]
    c = 2 * n if tip else len(F); add(m, vs, F[:c], True)
    if tip:
        o = 2 * n; add(tip, vs[o:], [tuple(i - o for i in f) for f in F[c:]], True)


def smooth(t):
    t = max(0, min(1, t)); return t * t * (3 - 2 * t)


def skirt(m, x, w, z, L, y0, out, q, teeth=5):
    """drapery of ice: runs over a ledge at height z, stands `out` studs before y0 and ends in a torn hem of icicles"""
    n = teeth * 2; vs = []; ph = q.uniform(0, 6); H = [q.uniform(.45, 1.0) * (1 if i % 2 else .18) * (1 - .45 * abs(i / n * 2 - 1) ** 2) for i in range(n + 1)]
    for r, (dz, o) in enumerate(((4.2, -1.3), (1.4, .3), (-.4, .92), (-1.7, 1.0), (None, .93))):
        for i in range(n + 1):
            u = i / n * 2 - 1; k = math.sqrt(max(0, 1 - .8 * u * u)); fold = .32 * (1 if i % 2 else -1) * (r > 0); zz = z + (dz if dz is not None else -1.7 - L * H[i]) + (1.3 * math.sin(u * 2.6 + ph) - .35 * u * u + .4 * math.sin(i * 2.1 + ph) * (r == 0)) * (r < 4)
            vs.append((x + u * w / 2 * (.9 + .1 * (r > 1)), y0 - out * o * k - fold * k + (1 - k) * 1.2, zz))
    c = n + 1; add(m, vs, [(r * c + i, (r + 1) * c + i, (r + 1) * c + i + 1, r * c + i + 1) for r in range(4) for i in range(n)], True)
    add(m, [(X, Y + .35, Z) for X, Y, Z in vs[2 * c:]], [(r * c + i, r * c + i + 1, (r + 1) * c + i + 1, (r + 1) * c + i) for r in range(2) for i in range(n)], True)


def fall(W, H, seed, tiers, streams, dense=1.0):
    """a frozen waterfall, W wide at the foot and H high: a glowing depth, round streams frozen one over another, torn
    drapery over the ledges, mounds and broken blocks at the foot. tiers = [(height, step out)]"""
    q = random.Random(seed); D0 = 3.4

    def front(x, z):  # how far the ice stands out at (x, z)
        u = x / (W / 2); d = D0 * math.sqrt(max(0, 1 - (u * .92) ** 2)) + .8 * math.sin(x * .55 + seed)
        for k, (h, s) in enumerate(tiers):
            d += s * smooth((h + 2.6 * math.sin(x * .24 + k * 2 + seed) - z) / 2.6 + .5)
        return -d
    # the depth: it glows low and in the middle, the dark streams close it at the sides and at the top
    sheet('glow', lambda u, v: ((u - .5) * W * .84 * (1 - .22 * v), front((u - .5) * W * .8, H * .8 * v - 2) + 1.5, H * .8 * v - 2), 12, 7, off=.5)
    # the streams: (centre, half width, count, how high, colour, radius)
    for c, hw, n, zt, m, r0 in streams:
        for i in range(n):
            u = (i + .5) / n * 2 - 1; x0 = (c + u * hw + q.uniform(-.3, .3) * hw / n) * W / 2; r = r0 * q.uniform(.65, 1.3); ph = q.uniform(0, 6)
            top = H * zt + q.uniform(-1, 1); P = []; R = []; N = 7
            for k in range(N + 1):
                t = k / N; z = top + (-2.5 - top) * t; x = x0 * (.8 + .24 * t) + .5 * math.sin(ph + t * 5)
                P.append((x, front(x, z) + (0 if m == 'ice_l' else .8) + (3 if k == 0 else 0), z)); R.append(r * (.62 if m == 'ice_d' and abs(x) < W * .3 and t > .32 and i % 3 else 1) * (.7 + .5 * t) * (1 + .16 * math.sin(ph * 3 + k * 2.2)))
            tube(m, P, R, 6 if r0 > 1 else 5, caps=False)
    # light in the seams between the streams
    for i in range(max(3, int(W / 7))):
        x0 = ((i + .5) / max(3, int(W / 7)) * 2 - 1) * W * .36 + q.uniform(-1.4, 1.4); a, b = q.uniform(1, 5), H * q.uniform(.45, .78); ph = q.uniform(0, 6)
        tube('glow_h' if i % 2 else 'glow', [(x0 * (1.02 - .2 * t) + .5 * math.sin(ph + t * 5), front(x0, a + (b - a) * t) + .15, a + (b - a) * t) for t in (0, .2, .4, .6, .8, 1)], [.1, .62, .8, .62, .42, .05], 5, caps=False)
    # the ledges: torn drapery, no two on one line
    for k, (h, s) in enumerate(tiers):
        x = -W * .47
        while x < W * .47:
            w = q.uniform(4.5, 11); X = x + w / 2; z = h + 2.6 * math.sin(X * .24 + k * 2 + seed) + q.uniform(-1.6, 1.6)
            if q.random() < .93:
                skirt(('ice', 'ice_l', 'ice', 'ice_l', 'ice_d')[q.randrange(5)], X, w * 1.25, z, q.uniform(4.5, 10) * (.8 + .06 * w), front(X, z - 2.4) + 1.1, q.uniform(1.6, 2.6), q, max(3, int(w / 1.5)))
            x += w * q.uniform(.72, 1.05)
    # the foot: the ice runs out over the lake in broad lobes; broken blocks, snow
    for i in range(max(3, int(W / 8))):
        x = q.uniform(-.5, .5) * W; r = q.uniform(2.4, 5); y = front(x * .8, 0) + .8
        lathe(('ice', 'ice_l', 'ice_d')[i % 3], [(r * 1.5, -1.5), (r * 1.4, .25), (r * 1.0, .9), (r * .62, 1.7 + r * .2), (r * .2, 2.2 + r * .5)], 9, at(x, y, 0, s=(1, .75, 1)), wob=.12, seed=i + seed)
    for i in range(max(5, int(W / 5))):
        s = -1 if i % 2 else 1; side = i < 4; x = s * (W * .5 + q.uniform(-2, 2.4)) if side else q.uniform(-.5, .5) * W; y = front(0, 0) * (.75 if side else 1) - q.uniform(-1.4, 1.6)
        shard((x, y, 0), q.uniform(1.6, 3.0) if side else q.uniform(.9, 1.8), q.uniform(2.5, 9) if side else q.uniform(.8, 2.2), (q.uniform(-1.4, 1.4), q.uniform(-1, .6)), seed * 10 + i, 'ice' if side else 'ice_d', w=.13)


def fall_great():
    """the middle one, 54 wide and 48 high: two broad steps, the upper sheet breaks over a ledge into deep icicles"""
    q = random.Random(3); F = Field((-31, -16, -4), (31, 6, 49), .5, 3)
    F.hull('ice', [(x, y, z) for x, z in ((-21, -6), (25, -6), (-24, 20), (25, 22), (-17, 52), (18, 52)) for y in (-.6, 7)], 1, .5, warp=1.1, size=9)
    for i in range(9):  # the upper sheet
        x = -17 + i * 4.3 + q.uniform(-.9, .9); r = q.uniform(1.5, 2.9); F.tube('ice', [(x * .86, 1, 51), (x * .92, -.6, 44), (x + q.uniform(-.8, .8), -1.6 - r * .3, 35), (x * 1.04, -3.4, 27)], [r * .8, r, r * .8, r * 1.15], 1.0, warp=.4, size=6)
    for x, z, w, d in ((-19, 28.5, 5.6, 4), (-9.6, 24.4, 6, 5), (.6, 21.4, 5.4, 4.8), (11.4, 25.4, 6.4, 5), (21.6, 30, 4.4, 3.4)):  # the ledge
        lip(F, x, -3.6, z, w, d, q, int(w * 1.05), 11)
    for x, r, x1 in ((-21, 2.8, -24), (-13.4, 3.4, -15), (-4.6, 2.4, -4), (1.6, 3.2, 3), (9.8, 2.2, 9), (17.4, 3.6, 19.6), (24, 2.0, 26)):  # the lower streams
        F.tube('ice', [(x, -2, 26), (x * 1.02, -3.4, 18), (x1 + q.uniform(-.8, .8), -4.8, 9), (x1, -6.4, 2), (x1 * 1.05, -8.6, -5)], [r * .7, r * .85, r, r * 1.25, r * 1.9], 1.3, warp=.6, size=6)
    lip(F, -10, -6.4, 9.6, 5.4, 3, q, 5, 6); lip(F, 13, -6.8, 7.2, 5, 3, q, 4, 5)
    for x, y, r, h in ((-19, -9, 6, 2.2), (-6, -10.5, 7, 1.6), (8, -10, 6, 2.4), (21, -9.5, 6.4, 1.8)):
        F.ball('ice', (x, y, -1), (r, r * .62, h + 1), 1.6)
    for x, y, r, h in ((-26, -5, 2.4, 7), (27, -5.4, 2.8, 5), (-1, -12.4, 1.2, 1.8), (15.4, -12.6, 1.5, 2.6)):
        block(F, (x, y, 0), r, h, (q.uniform(-.8, .8), -.4), int(300 + x), m='ice')
    fy = lambda x, z: -1.9 if z > 27 else -5.2
    for x, z0, z1, w, b in ((-12.6, 28, 43, .95, .5), (2.4, 29.5, 46, 1.25, -.7), (12.8, 27, 38, .7, .5), (-17.6, 3, 17, .9, -.5), (-8.4, 2, 16.5, 1.3, .7), (6.2, 2.5, 20, 1.45, .6), (13.4, 1.5, 15, .8, -.4), (21.4, 3, 18, .8, .5)):
        cleft(F, x, fy, z0, z1, w, 3.4, b, int(x * 7))
    body(F, 5600, lambda x, y, z: (y < 2.4) & (z > -3) & (z < 48))


def fall_left():
    """the left one, 26 wide: narrow and tall, one long braid that narrows in its waist"""
    q = random.Random(11); F = Field((-18, -13, -4), (18, 6, 47), .45, 11)
    F.hull('ice', [(x, y, z) for x, z in ((-11, -6), (12, -6), (-6.4, 22), (7, 22), (-10, 50), (9, 50)) for y in (-.4, 7)], 1, .5, warp=.9, size=7)
    for i, (x0, x1, x2, r) in enumerate(((-8, -3.6, -9.4, 1.9), (-4.6, 1.6, -4, 2.3), (-.4, -1.6, .6, 2.5), (3.4, 3.6, 5.4, 1.8), (7.2, 1.2, 9.4, 2.2))):
        F.tube('ice', [(x0, 1, 49), (x0 * .9, -.8, 41), ((x0 + x1) / 2, -2.2, 31), (x1, -3 - i % 2, 21), ((x1 + x2) / 2, -3.6, 11), (x2, -5.2, 3), (x2 * 1.15, -7.4, -5)], [r * v for v in (.9, 1, .85, .8, .95, 1.25, 1.9)], .9, warp=.4, size=5)
    lip(F, -5.6, -1.6, 37, 5.2, 3, q, 6, 12); lip(F, 6.2, -2.2, 29.6, 4, 2.6, q, 4, 7.5); lip(F, -6, -4.4, 14, 3.4, 2.4, q, 3, 5)
    for x, y, r, h in ((-6, -8, 5.6, 2), (6.6, -7.4, 5, 1.6)):
        F.ball('ice', (x, y, -1), (r, r * .62, h + 1), 1.5)
    block(F, (-14, -3.4, 0), 2.5, 9, (-.8, -.4), 81); block(F, (14, -3, 0), 2.1, 5, (.6, -.5), 82)
    for x, z0, z1, w, b in ((1.4, 24.5, 45, 1.1, .7), (-2.2, 3, 19, 1.15, -.8), (6.4, 5, 21, .75, .6), (-3.8, 27, 36, .5, .4)):
        cleft(F, x, lambda x, z: -1.9 if z > 26 else -4.4, z0, z1, w, 3.2, b, int(x * 7 + 3))
    body(F, 3300, lambda x, y, z: (y < 2.4) & (z > -3) & (z < 46))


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
    body(F, 3100, lambda x, y, z: (y < 2.6) & (z > -3) & (z < 44))


def arch():
    """a bridge of ice over the hall: 122 between its feet, its crown 37 high; flowstone and icicles under it, snow on its back"""
    q = random.Random(8); F = Field((-74, -11, -6), (74, 11, 48), .8, 8); N = 18; P, R = [], []
    for i in range(N + 1):
        t = pi * i / N; c, s = math.cos(t), max(0, math.sin(t)); P.append((-61 * math.copysign(abs(c) ** .8, c) + 1.2 * math.sin(i * 1.7), 3 * math.sin(t * 2) + math.sin(i * 2.3), -6 + 45 * s ** .72 + 1.2 * math.sin(i * 1.1 + 1) * s)); R.append((3.0 + 5.4 * abs(c) ** 1.9) * q.uniform(.86, 1.16))
    F.tube('ice', P, R, 1, warp=1.0, size=8)
    for i in range(3, N - 2):  # rolls of flowstone under it, icicles out of them, drifts on its back
        x, y, z = P[i]; r = R[i]
        if q.random() < .75:
            lip(F, x + q.uniform(-2, 2), y - r * .3, z - r * .75, q.uniform(2.6, 4.6), r * .7, q, q.choice((1, 2, 3, 4)), q.uniform(5, 10), r=(.55, 1.1))
        F.ball('snow', (x + q.uniform(-1, 1), y - .3, z + r * .86), (q.uniform(3, 5.4), r * .74, 1.1), 1.0)
    for s in (-1, 1):
        for x, y, r, r2 in ((50, -5, 1.7, 3), (55, -7, 2.2, 3.6), (61, -7.4, 2, 4), (57, 6, 2.2, 3.6)):  # old drips down its feet
            j = 2 if s < 0 else N - 2; F.tube('ice', [(s * (x - 7), y * .3, 22), (s * (x - 3), y * .72, 13), (s * x, y * .9, 5), (s * (x + 1), y * 1.15, -7)], [r * .5, r * .8, r, r2], 1.6)
        block(F, (s * 67, -3, 0), 3, 9, (s * 1, -.4), 90 + s, z0=-6); drift(F, s * 62, -8.4, 7, 2); drift(F, s * 50, -4, 5, 1.2)
    body(F, 3500, lambda x, y, z: z > -4)


def icicles(v):
    """grown out of a boss of flowstone that sits 5 studs in the ceiling (z = 0)"""
    q = random.Random(40 + v); W, n, L = ((8.4, 14, 17), (5.6, 8, 13))[v]; F = Field((-W * 1.4, -W * 1.4, -L * 1.15 - 3), (W * 1.4, W * 1.4, 6), .42, v + 4)
    F.ball('ice', (0, 0, 2.4), (W * 1.12, W * .95, 4.2), 1, warp=.8, size=5); F.ball('ice', (W * .45, W * .2, .6), (W * .6, W * .55, 3.4), 1.6); F.ball('ice', (-W * .4, -W * .15, 0), (W * .5, W * .5, 3.2), 1.6)
    for k in range(n):
        a = k * 2.4; d = W * .82 * math.sqrt((k + .3) / n); l = L * (1 - (d / W) ** 1.2 * .7) * q.uniform(.4, 1.1); p = (math.cos(a) * d, math.sin(a) * d * .85, -.4 + 1.2 * (d / W)); r = .5 + l * .085; F.tube('ice', [p, (p[0], p[1], p[2] - 2 - l * .15)], [r * 1.6, r * .85], 1.3); F.hang.append((p, l + 1.4, r, (q.uniform(-.3, .3), q.uniform(-.3, .3))))
    body(F, (440, 300)[v], lambda x, y, z: z < 4.4)


def column():
    """a pillar grown together of ice that dripped for a thousand years: 40 high (scaled to the ceiling)"""
    q = random.Random(5); F = Field((-10, -10, -5), (10, 10, 42), .5, 5)
    F.tube('ice', [(0, 0, -5), (.4, 0, 3), (-.5, 0, 11), (.5, .3, 21), (0, 0, 30), (.3, 0, 36), (0, 0, 43)], [6, 4.4, 3.0, 2.2, 2.8, 4.4, 7.4], 1, warp=.6, size=5)
    for k in range(7):
        a = 2 * pi * k / 7 + q.uniform(-.3, .3); e = lambda r: (math.cos(a + r * .03) * r, math.sin(a + r * .03) * r); w = q.uniform(.7, 1.5)
        F.tube('ice', [(*e(7), 41), (*e(4.6), 35), (*e(2.9), 27), (*e(2.3), 19), (*e(3.1), 10), (*e(4.8), 3), (*e(6.8), -4)], [w * v for v in (1.5, 1.2, .9, .8, 1, 1.4, 1.9)], .6)
    lip(F, -3.4, -2.8, 33.4, 3.6, 2.8, q, 4, 9); lip(F, 4, -2, 35, 3.4, 3, q, 4, 7); lip(F, .6, -2.6, 22.6, 2.8, 2, q, 2, 5); drift(F, -2, -5, 5, 1.5)
    body(F, 1150, lambda x, y, z: (z > -4) & (z < 41) & (y < 6))


def curtain():
    """a small frozen fall on a plain wall: 24 wide, 34 high (scaled to the ceiling), no light in it"""
    q = random.Random(44); F = Field((-16, -9, -4), (16, 5, 37), .5, 44)
    for x, r, zt in ((-10, 1.5, 30), (-6.4, 2.3, 38), (-2, 1.7, 38), (2.4, 2.6, 38), (7, 1.8, 38), (10.6, 1.3, 26)):
        F.tube('ice', [(x * .8, 2.6, zt), (x * .86, -.4, zt - 6), (x * .95 + q.uniform(-.8, .8), -1.8, zt * .5), (x, -3, 6), (x * 1.12, -4.6, -4)], [r, r, r * .85, r * 1.2, r * 1.9], .9, warp=.45, size=5)
    F.hull('ice', [(x, y, z) for x in (-9, 9) for y in (.6, 6) for z in (-5, 38)], 1, .5, warp=.8, size=6)
    lip(F, -5.6, -1.6, 25.4, 4.2, 2.4, q, 4, 9); lip(F, 4.4, -2.2, 18.6, 5, 2.6, q, 5, 7.5); drift(F, 0, -5, 11, 1.6)
    body(F, 1000, lambda x, y, z: (y < 2.2) & (z > -3) & (z < 36))


def serac(v):
    """the glacier broken into a few big standing blocks: worn edges, snow on their heads, their feet drifted over"""
    F = Field((-18, -9, -5), (18, 9, 30), .5, v); B = ([((-8, 1, 0), 4.6, 13, (-1.6, 0)), ((-.4, 2.6, 0), 5.6, 24, (.8, 1)), ((8.6, 1.4, 0), 4.6, 16, (1.8, .4)), ((3, -4, 0), 2.6, 5, (.6, -.6))],
        [((-7, 2, 0), 5.0, 10, (-1.8, .4)), ((3.4, 2.4, 0), 5.2, 19, (2.2, .8)), ((-1.6, -3.6, 0), 2.6, 5.4, (-.8, -.6)), ((11, .6, 0), 3.4, 7, (1.6, -.4))])[v - 1]
    for k, (c, r, h, l) in enumerate(B):
        block(F, c, r, h, l, v * 100 + k, n=5 + k % 2, z0=-6, soft=.4)
    F.tube('ice', [((-3.6, -2.4, 3), (-1, -1.8, 4))[v - 1], ((-2.8, -3, 13), (.4, -2.6, 12))[v - 1]], [.1, .4], .3, flat=3, cut=True)
    drift(F, -7, -4, 7, 2.2); drift(F, 7, -4.4, 8, 2.6); drift(F, -1, -5.6, 5, 1.2)
    body(F, 900, lambda x, y, z: (z > -3) & (y < 5.5), flat=True)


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
        a = 2 * pi * k / 5 + q.uniform(-.4, .4); p = Vector((math.cos(a) * R * .95, math.sin(a) * R * .66)); d = -p.normalized(); w = q.uniform(.12, .38)
        for j in range(q.choice((3, 4, 5))):
            g = q.uniform(-.65, .65); e = Vector((d.x * math.cos(g) - d.y * math.sin(g), d.x * math.sin(g) + d.y * math.cos(g))); z = p + e * q.uniform(2, 5); s = Vector((-e.y, e.x)); w2 = w * q.uniform(.45, .85)
            add('ice_l', [(*(p - s * w), .12), (*(p + s * w), .12), (*(z + s * w2), .12), (*(z - s * w2), .12)], [(0, 3, 2, 1)])
            if j == 1:
                f = p + (e + s * q.choice((-1, 1))).normalized() * q.uniform(2, 4); add('ice_l', [(*(p - s * w * .5), .12), (*(p + s * w * .5), .12), (*f, .12)], [(0, 1, 2), (2, 1, 0)])
            p, w = z, w2


def shards():
    q = random.Random(12); F = Field((-9, -7, -2), (9, 7, 5), .3, 12)
    for k in range(5):
        a, d = k * 2.4, 1 + 2.6 * math.sqrt(k); block(F, (math.cos(a) * d * 1.3, math.sin(a) * d * .8, 0), q.uniform(.7, 1.6), q.uniform(.5, 2.4), (q.uniform(-.7, .7), q.uniform(-.5, .5)), 300 + k, z0=-1.6, cap=k % 2 == 0)
        drift(F, math.cos(a) * d * 1.3 + .6, math.sin(a) * d * .8 - .6, 2, .35)
    body(F, 300, lambda x, y, z: z > -.7, flat=True)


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
    body(F, 1700, lambda x, y, z: (z > -3.4) & (y < 5))


def door():
    """the mouth of a passage: old ice grown down both sides, a roll of it over the way with a fringe of icicles; 26 clear, 18 high"""
    q = random.Random(27); F = Field((-28, -8, -5), (28, 8, 29), .6, 27)
    F.tube('ice', [(-21, 1, -6), (-20.4, 1, 6), (-18.6, .6, 15), (-11, 0, 21.4), (1, .4, 23), (12, 0, 21.6), (19, .6, 15), (21, 1, 5), (21.6, 1, -6)], [4.6, 3.4, 2.8, 2.4, 2.7, 2.3, 2.9, 3.6, 4.8], 1, warp=.9, size=6)
    F.tube('ice', [(-24, 2.6, -6), (-24, 2.6, 24)], 4, 1.6, warp=.6); F.tube('ice', [(24, 2.6, -6), (24, 2.6, 24)], 4, 1.6, warp=.6); F.tube('ice', [(-17.4, -1.6, 16), (-18.6, -2.4, 7), (-19.4, -3.6, -4)], [.8, 1.2, 2.2], 1)
    for x, w, z in ((-14, 2.6, 18.6), (-5.4, 3, 21), (4.6, 3.4, 21.4), (14.2, 2.4, 18.8)):
        lip(F, x, -.8, z, w, 1.8, q, 3, 3.2 if abs(x) < 12 else 6, r=(.4, .8))
    block(F, (-20.6, -4.6, 0), 2.2, 6, (.4, -.4), 821); drift(F, -21, -5, 6, 2); drift(F, 21.4, -4.6, 7, 2.6)
    body(F, 1300, lambda x, y, z: (z > -3.4) & (abs(x) < 26))


def icehole():
    """fishing on the lake: chopped blocks round the hole (one with a fish in it), a stool, a rod, a catch, a warm lantern"""
    q = random.Random(9); R = 5.0
    for k in range(11):
        a = 2 * pi * k / 11 + q.uniform(-.1, .1); s = q.uniform(.8, 1.35)
        if k in (8, 9):
            continue
        M = at(math.cos(a) * R, math.sin(a) * R, .2, rz=math.degrees(a) + q.uniform(-18, 18), rx=q.uniform(-10, 10), ry=q.uniform(-12, 12)); cut([(x * .95 * s, y * 1.3 * s, z * s) for x in (-1, 1) for y in (-1, 1) for z in (-.5, 1.1)], M, 'ice' if k % 3 else 'ice_d', 'ice_l', .13, 'snow' if k % 2 else None)
    B = at(-8.4, 2.2, 0, rz=-14); cut([(x * 2.6, y * 1.5, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 3.6)], B, 'ice', 'ice_l', .2, 'snow')  # the block with a frozen fish
    add('fish_d', [B @ Vector((x * 1.35, -1.54, 1.75 + z * 1.35)) for x, z in ((1.45, 0), (.9, .42), (0, .6), (-.7, .3), (-1.35, .62), (-1.2, 0), (-1.35, -.55), (-.7, -.25), (0, -.5), (.9, -.36))], [tuple(range(9, -1, -1))])
    for M, s in ((at(-7, -3.4, .1, rz=30), 1.2), (at(-5.4, -4.6, .1, rz=80), 1.0), (at(-8.4, -5.0, .1, rz=-20), 1.35)):
        fish(M, s)
    S = at(6.2, -4.6, 0, rz=40); cyl('wood', (0, 0, 1.7), 1.25, .4, 8, M=S); shag((0, 0, 2.1), (1.15, 1.15), .3, 3, ('fur', 'fur_l'), S, 1, .8)
    for k in range(3):
        a = 2 * pi * k / 3; tube('wood_d', [(math.cos(a) * 1.2, math.sin(a) * 1.2, -.3), (math.cos(a) * .5, math.sin(a) * .5, 1.8)], .17, 4, M=S)
    tube('wood', [(7.6, -2.4, -.6), (5.6, -1.5, 3.4), (2.2, -.4, 6.0), (.9, 0, 5.8)], [.2, .16, .1, .05], 4); tube('rope', [(.9, 0, 5.8), (.6, .2, -.8)], .04, 3, caps=False)
    lantern((8.6, -5.4, 0), 1.7); crate(at(9.8, -1.8, 0, rz=24), 2.4); tube('wood_d', [(3.4, 6.2, 0), (4.6, 6.6, 6.2)], .18, 4); tube('iron', [(3.5, 6.23, .4), (3.2, 6.1, -1.4)], [.3, .05], 4)


# ------------------------------------------------------------------------------------------------ the Harpies' Chimney
def nest(M, R, seed, eggs=3):
    q = random.Random(seed)
    for k in range(int(9 * R ** .8)):
        a = k * 2.4 + q.uniform(-.3, .3); r = R * q.uniform(.78, 1.05); z = q.uniform(0, R * .42); L = R * q.uniform(.42, .85); t = a + pi / 2 + q.uniform(-.5, .5); c = Vector((math.cos(a) * r, math.sin(a) * r, z)); d = Vector((math.cos(t), math.sin(t), q.uniform(-.25, .35)))
        tube('wood' if k % 3 else 'wood_d', [c - d * L, c + d * L * .2 + Vector((0, 0, .1 * R)), c + d * L], [.2, .19, .04], 4, False, M, False)
    lathe('wood_d', [(R * .95, -.1 * R), (R * .98, .18 * R), (R * .6, .2 * R), (.1, .06 * R)], 9, M)
    for k in range(eggs):
        a = 2 * pi * k / max(1, eggs) + .6; ball('egg', (math.cos(a) * R * .3, math.sin(a) * R * .3, R * .3), (R * .2, R * .2, R * .28), 8, 5, M)
    for k in range(int(R * 2)):
        a = q.uniform(0, 6.3); p = Vector((math.cos(a) * R, math.sin(a) * R, R * .25)); d = Vector((math.cos(a), math.sin(a), q.uniform(-.2, .9))).normalized(); e = Vector((-math.sin(a), math.cos(a), 0)) * R * .1; L = R * q.uniform(.5, .8); m = 'feather' if k % 2 else 'feather_l'
        add(m, [p, p + d * L * .5 + e, p + d * L, p + d * L * .5 - e], [(0, 1, 2, 3), (3, 2, 1, 0)], False, M)


def stack(c, h, r0, r1, seed, z0=-13):
    """a stack of dark rock tapering up, split along its height, snow and icicles on its ledges -> the top's centre"""
    q = random.Random(seed); x, y = c; r = lambda z: r1 + (r0 - r1) * (1 - max(0, min(1, z / h))) ** 1.5 + (r0 * .22 if z < 0 else 0); z = z0; k = 0
    lean = q.uniform(-1.2, 1.2)
    while z < h - 1:
        th = min(q.uniform(7, 11), h - z); th = h - z if h - z - th < 3 else th
        if z < 0:
            th = 2.5 - z
        for j in range(3):  # three pillars side by side make the shaft of it
            a = 2 * pi * j / 3 + k * .9 + seed; e = r((z + th) if z > 0 else 0) * .5; ra = r(z) * .62; rb = r(z + th) * .6;
            if z < 0:  # the foot: wide and in one line down to the ground
                e, ra, rb = r0 * .62, r0 * .9, r0 * .8
            top = z + th - (q.uniform(.8, 3) if j and z + th < h else 0); P = []
            for f, g, zz in ((0, ra, z - 1.5), (.5, (ra + rb) / 2 * 1.08, z + th * .45), (1, rb, top)):
                for i in range(6):
                    b = 2 * pi * i / 6 + j + seed; m = g * q.uniform(.86, 1.14); P.append((x + lean * max(0, z + th * f) / h + math.cos(a) * e + math.cos(b) * m, y + math.sin(a) * e + math.sin(b) * m, zz + (q.uniform(-.7, .7) if f == .5 else 0)))
            hull('rock' if (j + k) % 3 else 'rock_d', P)
            if z + th > 2:
                rock('snow', (x + lean * (z + th) / h + math.cos(a) * e, y + math.sin(a) * e, top), (rb * .86, rb * .8, .55), seed * 30 + k * 3 + j, 10)
                for i in range(3):
                    b = -pi / 2 + q.uniform(-1.4, 1.4); L = q.uniform(1.5, 4.6); icicle((x + lean * (z + th) / h + math.cos(a) * e + math.cos(b) * rb * .95, y + math.sin(a) * e + math.sin(b) * rb * .95, top + .1), L, .24 + L * .06, 'ice_l' if i else 'ice', 4)
        z += th; k += 1
    return x + lean, y, h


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
    for x, y, z in ((-1.4, -3.6, 9.4), (4.6, -3.4, 5), (-9.6, -3.8, 2.4), (-13, -2.6, 5.6), (9.4, -5.6, -3)):
        for i in range(3):
            F.hang.append(((x + i * .9 - .9, y + .4, z), q.uniform(1.4, 4.2), .36, (0, 0)))
    body(F, 2700, lambda x, y, z: (z > -13) & (y < 9))
    for (x, y, z), R, s in zip(H, (6.0, 4.8, 4.2), (1, 2, 3)):
        nest(at(x, y, z + .5, rz=s * 40), R, s, 3 if s < 3 else 2)
    for a, b, c, d in (((-1.6, -.8, 14.6), (-5.4, -4.6, 8.0), (-8.0, -4.4, 8.6), (-10.4, -3.2, 11.0)), ((5.4, 0, 13.4), (8.4, -4.2, 1.4), (9.4, -6.4, -5), (8.6, -7.4, -10.6))):  # the climbers' ropes: slack, each on its iron hook
        tube('rope', spline([a, b, c, d], 3), .17, 4); H_ = Vector(a); tube('iron', [H_ + Vector((0, 1.4, .1)), H_ + Vector((0, -.4, 0)), H_ + Vector((0, -.6, .5))], [.2, .2, .1], 4)
        for k in range(2):
            tube('rope', [H_ + Vector((math.cos(t) * .5, -.45, -.4 + math.sin(t) * .55 - k * .16)) for t in (0, 1.3, 2.6, 3.9, 5.2, 6.3)], .13, 3, caps=False)
    tube('iron', [Vector((-10.4, -2.0, 11.2)), Vector((-10.4, -3.5, 11.0))], .2, 4)


def crag():
    """a buttress of split rock with a nest on its shoulder; 18 wide, 20 high"""
    F = Field((-12, -8, -5), (12, 9, 23), .5, 12)
    for c, r, h, l in (((-5.4, 3.4, 0), 4.6, 19, (-.6, .8)), ((1, 2.4, 0), 5.4, 14, (.2, .4)), ((6.4, 2.4, 0), 4.0, 8.4, (.8, .2)), ((-2.6, -2.4, 0), 3.4, 6.4, (-.2, -.4)), ((3.4, -2.6, 0), 2.6, 3.6, (.2, -.4))):
        block(F, c, r, h, l, int(900 + c[0] * 10), n=6, z0=-6, m='rock', k=.86, soft=.2)
    for x, z in ((-1, 9), (.6, 8.6), (3, 9.4), (5.6, 5.6)):
        F.hang.append(((x, -1.6 if z > 8 else -.6, z), 2.4 + abs(x) * .4, .4, (0, 0)))
    drift(F, -5, -4.8, 6, 1.6); drift(F, 6, -4.4, 6, 1.4); z = surf(F, 1, y=2.2) or 14; body(F, 900, lambda x, y, z: (z > -3) & (y < 6), flat=True); nest(at(1, 1.8, z), 4.2, 6, 2)


def bivouac():
    """the climbers' camp on a ledge of the rock wall: an ochre tent on planks 16 up, its beams let into the rock, a lantern, a rope ladder down the rock face"""
    q = random.Random(4); F = Field((-14, -6, -5), (14, 12, 36), .56, 4)
    for c, r, h, l in (((-7.6, 5.4, 0), 6, 27, (.4, 1)), ((0, 6.2, 0), 7, 34, (-.4, 1)), ((8, 5.6, 0), 5.6, 22, (.6, .8)), ((-9.4, .6, 0), 4, 9, (-.6, .4)), ((-1.4, 1.2, 0), 5.6, 14.4, (0, .4)), ((6.6, .8, 0), 4.6, 12, (.4, .6))):
        block(F, c, r, h, l, int(950 + c[0] * 10), n=6, z0=-6, m='rock', k=.86, soft=.2)
    drift(F, -6, -3.6, 7, 1.8); drift(F, 7, -3.4, 6, 1.6); z = 16
    f = lambda x, z: next((v for v in (surf(F, x + d, z=z) for d in (0, .6, -.6, 1.2, -1.2)) if v is not None), 3)
    for x in (-5.4, -.4, 5.0):  # beams into the rock, struts from under them to the wall
        tube('wood_d', [(x, 5, z), (x, -6.6, z)], .36, 5); y = f(x, 9.6); tube('wood', [(x, y + 1, 9.2), (x, -5.0, z - .3)], .3, 5)
    for x in (-5.4, 5.0):
        y = f(x * .8, 27); tube('rope', spline([(x, -6.4, z + .2), (x * .92, (y - 6) / 2 - .3, z + 4.6), (x * .8, y + .6, 27)], 3), .13, 4); tube('iron', [(x * .8, y + .8, 27), (x * .8, y - .4, 27)], .2, 4)
    F.hang += [((x, f(x, zz) + .3, zz), L, .4, (0, 0)) for x, zz, L in ((-9, 7.6, 2.4), (-3, 12.8, 3), (7.6, 11, 2.6), (8.6, 10.6, 1.6))]; body(F, 1150, lambda x, y, z: (z > -3) & (y < 8.5), flat=True)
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
    body(F, 1100, lambda x, y, z: (z < 29) & (np.hypot(x, y) < 21.5), flat=True)
    add('sky', [(math.cos(2 * pi * j / 14) * 22, math.sin(2 * pi * j / 14) * 22, 28.6) for j in range(14)], [tuple(range(13, -1, -1))])


# --------------------------------------------------------------------------------------------------- the Yeti King's Den
def tuskcurve(P, r, M=None, m='tusk'):
    W = spline(P, 4); n = len(W); tube(m, W, [r * (1 - .9 * (i / (n - 1)) ** 1.6) for i in range(n)], 8, M=M)
    for i, f in ((1, 1.12), (3, 1.08)):
        tube('tusk_d', [W[i], W[i].lerp(W[i + 1], .6)], r * f * (1 - .9 * (i / (n - 1)) ** 1.6), 8, False, M)


def helm(M, s=1.0):
    lathe('iron', [(.95 * s, 0), (1.0 * s, .7 * s), (.72 * s, 1.35 * s), (.1, 1.75 * s)], 8, M); box('iron', (0, -.95 * s, .1 * s), (.3 * s, .2 * s, 1.0 * s), M); lathe('gold', [(1.0 * s, .02), (1.09 * s, .05), (1.09 * s, .3 * s), (1.0 * s, .34 * s)], 8, M)


def throne():
    """the seat of the Yeti King: a heap of glacier ice he broke himself, hides thrown over it, the tusks of mammoths stuck round it (one is
    broken), behind it a low wall of leaning slabs with light in its cracks; plunder lies where it fell. 38 wide, 29 high"""
    q = random.Random(1); F = Field((-22, -14, -5), (22, 11, 28), .5, 1)
    for c, r, h, l, n in (((-5.6, -3, 0), 7.4, 1.9, (0, 0), 7), ((6.4, -1.4, 0), 8.2, 2.4, (0, 0), 7), ((-1, 1.6, 0), 8.6, 4.4, (.2, 0), 7), ((.6, 3.4, 0), 6.6, 6.6, (0, 0), 6), ((2.2, -8.4, 0), 4.6, 1.0, (0, 0), 6)):  # the heap: ledges, not stairs
        P = [(c[0] + math.cos(a) * r * k * q.uniform(.86, 1.12), c[1] + math.sin(a) * r * .74 * k * q.uniform(.86, 1.12), z + q.uniform(-.35, .35) * (z > 0)) for a in [2 * pi * (j + q.uniform(-.25, .25)) / n for j in range(n)] for k, z in ((1.12, -5), (.94, h))]; F.hull('ice', P, .5, .3, warp=.3, size=3)
    block(F, (-7.4, 1.6, 0), 2.6, 10.6, (-.4, .4), 41, k=.9); block(F, (7.8, 2.2, 0), 3.0, 9.4, (.8, .2), 42, k=.9, n=6)
    for x, r, h, l in ((-13.4, 3.6, 14, -3.6), (-7.6, 4.0, 18.6, -2.2), (-1.8, 4.4, 20.4, -.9), (4.6, 4.2, 22.6, 1.0), (10.4, 3.6, 16.8, 2.8), (15.2, 3.0, 10.4, 3.6)):  # the leaning wall behind
        block(F, (x, 8 + abs(x) * .06, 0), r, h, (l, 1.0), int(500 + x * 3), n=5, k=.8, z0=-5)
    for x, z0, z1, w, b in ((-4.9, 8, 18.4, .55, .5), (1.6, 13, 20.6, .6, -.5), (7.6, 7.4, 17.4, .7, .5), (-10.8, 4, 11, .45, -.4)):
        cleft(F, x, lambda x, z: 5.0 + abs(x) * .05, z0, z1, w, 3.6, b, int(x * 3 + 50))
    drift(F, -13, -7, 6, 1.4); drift(F, 13.6, -6, 6.4, 1.8); DRIFT[0] = 0; body(F, 3000, lambda x, y, z: (z > -2.4) & (y < 9.5))
    for c, r, m, rz, rx in (((-.4, 4.9, 13.4), (4.8, 6.0, .9), 'fur', 4, 76), ((-2.6, 3.7, 10.0), (3.0, 3.8, .8), 'fur_g', 14, 70), ((.4, 1.2, 7.1), (6.2, 3.8, 1.1), 'fur_l', 6, 4), ((-2.4, -2.4, 6.0), (4.2, 2.8, .8), 'fur', -18, 30), ((3.2, -3.4, 4.7), (3.8, 3.2, .8), 'fur_g', 24, 26), ((-.8, -6.4, 2.9), (4.8, 3.4, .7), 'fur', -8, 22), ((-7.8, 1.6, 10.9), (2.6, 3.2, .8), 'fur_g', 10, 4), ((8.6, 2, 9.7), (3.0, 2.8, .8), 'fur', -14, 4)):
        pelt(c, r, m, rz, rx)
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
    # the depth: a bowl of broken facets, brightest behind the back of the beast, down to navy at its rim
    nu, nv = 26, 18; V = []; T = []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu * 2 - 1, j / nv; x = u * 24; z = -2 + 34 * v; r = min(1.2, math.hypot(u, (v - .45) * 2)); V.append((x + q.uniform(-.55, .55), 6.4 - 6.0 * r ** 2.2 + q.uniform(-.35, .35), z + q.uniform(-.6, .6)))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; b = a + nu + 1; T += [(a, a + 1, b + 1), (a, b + 1, b)] if (i + j) % 2 else [(a, a + 1, b), (a + 1, b + 1, b)]
    L = []
    for t in T:
        c = sum((Vector(V[i]) for i in t), Vector()) / 3; dx, dz = (c.x + .6) / 1.75, c.z - 20.5; w = math.atan2(dz, dx); L.append((math.hypot(dx, dz) * (1 + .13 * math.sin(3 * w + 1) + .1 * math.sin(7 * w)) + q.uniform(-.5, .5), t))
    L.sort(); n = len(L)
    for m, a, b in (('glow', 0, .17), ('glow_m', .17, .34), ('glow_d', .34, .52), ('glow_n', .52, .74), ('abyss', .74, 1)):
        P = [t for _, t in L[int(a * n):int(b * n)]]; use = sorted({i for t in P for i in t}); k = {v: i for i, v in enumerate(use)}; add(m, [V[i] for i in use], [tuple(k[i] for i in t) for t in P])
    # the beast, its side to the hall, its head to the left: 28 long, 23 high, 6 deep
    F = Field((-20, -4.6, -1), (14, 5.4, 26), .36, 5); B = lambda c, r, k=1.6, m='mam', **a: F.ball(m, c, r, k, **a)
    B((-3.6, .4, 16.6), (5.6, 2.9, 6.0)); B((1.4, .4, 13.4), (8, 3.2, 5.6)); B((7.8, .4, 11.6), (4.6, 2.8, 5.2)); B((0, .4, 10), (6.4, 2.7, 3.4))
    B((-10.6, .4, 16.2), (3.0, 2.2, 4.0), 1.2); B((-9.9, .4, 20.4), (2.2, 1.7, 1.9), 1.2); B((-12.2, .4, 14.2), (1.9, 1.6, 2.6), 1.0)
    F.tube('mam', spline([(-12.6, .4, 15.4), (-14.2, .3, 11.4), (-14.8, 0, 7.4), (-14.0, -.4, 4.0), (-14.8, -.8, 2.4), (-16.4, -1, 2.8)], 3), [1.9, 1.8, 1.7, 1.55, 1.45, 1.35, 1.25, 1.15, 1.05, .98, .9, .82, .74, .66, .58, .5], .9)
    for x, y, x1, r in ((-5.4, -1.5, -5.8, 1.9), (-2.4, 2.1, -1.6, 1.8), (7.0, -1.4, 8.4, 2.0), (4.6, 2.2, 5.2, 1.8)):
        F.tube('mam', [(x, y, 11), (x * .98, y * 1.1, 6), (x1, y * 1.1, 3), (x1, y * 1.1, -.4)], [r * 1.35, r, r * .78, r * .98], 1.0)
    F.ball('mam_d', (-8.4, -2.0, 16.4), (1.2, .5, 2.2), .3); F.tube('mam', [(11.6, .4, 13), (13, .3, 9.6), (12.8, .2, 6)], [.8, .45, .2], .8)
    F.ball('mam_l', (-10, .4, 21.2), (1.9, 1.5, 1.4), .3); F.ball('hole', (-12.2, -1.36, 15.3), (.3, .26, .34), .05)
    tone = lambda T, c, n, op, th, near=None: np.where((T == 'mam') & ((n[:, 2] < -.25) | (c[:, 1] > 1.2) | (c[:, 2] < 5.5)), 'mam_d', T)
    fr = lambda x, z: surf(F, x, z=z); body(F, 2300, lambda x, y, z: (z > .2) & (y < 3.4), tone)
    def coat(m, n, X, Z, L0, L1, w, lean, back=.05):  # locks in the field of the flank: long ones first
        for k in range(n):
            x = X[0] + (X[1] - X[0]) * (k + q.uniform(.1, .9)) / n; z = Z(x) + q.uniform(-.9, .9); y = fr(x, z)
            if y is not None and y < 2:
                lock(m, (x, y - .02, z), (lean + q.uniform(-.25, .25), -.1, -1), q.uniform(L0, L1), w * q.uniform(.75, 1.3))
    belly = lambda x: 9.4 + .25 * math.sin(x * 1.3)
    coat('mam_d', 30, (-9, 11), lambda x: belly(x) - .4, 3.6, 6.2, .72, .12); coat('mam', 34, (-9.4, 11.4), lambda x: belly(x) + 2.6, 3, 5, .7, .15); coat('mam_l', 22, (-8.6, 10.6), lambda x: 14.6 - max(0, x) * .24, 2.4, 4.6, .62, .22)
    coat('mam', 26, (-8.4, 10), lambda x: 17.4 - max(0, x + 1) * .42, 2.2, 3.8, .66, .25); coat('mam_l', 14, (-7.6, 1.4), lambda x: 20.2 - abs(x + 3.4) * .3, 1.8, 3.2, .55, .3)
    coat('mam_d', 9, (-12.6, -9), lambda x: 13.6, 1.8, 3.6, .5, .1); coat('mam_l', 8, (-12.2, -8.6), lambda x: 19.6, 1.4, 2.8, .45, .2)
    for x in (-5.6, 7.4):
        coat('mam_d', 7, (x - 1.9, x + 2.1), lambda x: 6.6, 2.2, 3.6, .55, .05)
    for k in range(16):  # the crest against the light
        x = -10.8 + k * 1.35; z = surf(F, x, y=.4)
        if z:
            lock('mam_d' if k % 3 else 'mam_l', (x, .3, z - .5), (1, 0, .3 - k * .03), q.uniform(1.6, 2.8), .55, .6)
    for s, P in ((-1, [(-11.6, -1.0, 13.0), (-12.8, -2.4, 9.4), (-15.6, -3.8, 6.6), (-19.2, -4.0, 6.8), (-21.0, -3.0, 10.0), (-20.0, -1.8, 13.4)]), (1, [(-11.8, 1.6, 13.2), (-13.8, 2.4, 9.8), (-16.8, 2.0, 8.2), (-19.0, .8, 10.2), (-18.6, -.2, 13.2)])):
        tuskcurve(P, .98 if s < 0 else .85)
    trapper(14.4, -2.4, .9, 7.0, 0, 1); trapper(17.4, -3.6, .9, 6.6, 1, 2); trapper(20.2, -1.8, .9, 8.0, 2, 3)
    # the ice round it: thick rolls over the hollow, jambs, lumps frozen over its feet and its rump
    F = Field((-34, -10, -5), (34, 8, 39), .65, 9); N = 11; P = [(-24.4 * math.cos(pi * k / N) * (1 + .05 * math.sin(k * 2.3)), 1.4 + .8 * math.sin(k * 1.9), -2 + 34 * math.sin(pi * k / N) ** .62) for k in range(N + 1)]
    F.tube('ice', P, [4.8, 4.0, 3.6, 3.7, 4.2, 3.4, 4.2, 3.6, 4.0, 3.8, 4.6, 5.2], 1, warp=1.0, size=7); F.tube('ice', [(-30, 3, -5), (-29.4, 3, 12), (-23, 3, 27), (0, 3, 35), (23, 3, 27), (29.4, 3, 12), (30, 3, -5)], 4, 2, warp=.8, size=9)
    for x, w, L_ in ((-15, 3, 3.6), (-4, 3.4, 2.6), (8, 4.4, 4.6), (16.6, 3, 8)):
        lip(F, x, -1.8, 29.6 - .032 * x * x, w, 2, q, 3, L_)
    F.ball('ice', (0, 1.6, -1.2), (24, 6, 2.9), 1.4, warp=.5, size=6)  # the dark ice its feet stand in
    for c, r in (((-9.4, -2.4, .4), (3.6, 2.4, 3.4)), ((10.6, -1.4, 1), (2.6, 2.2, 6.6)), ((2.4, -3.0, .2), (3.4, 2, 2.4)), ((-19, -3.4, 0), (4, 3, 4))):
        F.ball('ice', c, r, 1.6, warp=.5, size=4)
    block(F, (-26.6, -2.8, 0), 2.8, 11, (1.2, .3), 601, z0=-5); block(F, (26.4, -2, 0), 3.4, 17, (-1.4, .4), 602, z0=-5); block(F, (20.6, -5.4, 0), 2, 5, (-.4, -.4), 603, z0=-5); drift(F, -15, -6.4, 7, 1.4); drift(F, 7, -6, 8, 1.0)
    body(F, 2500, lambda x, y, z: (z > -3) & (y < 4.6) & (z < 37))
    for P, w in (([(-21, 25), (-17.6, 21), (-18.4, 16.6), (-16.4, 13)], .3), ([(21, 23), (16.8, 18.6), (17.4, 13.6), (14.6, 9.6)], .32), ([(17.2, 17.4), (13.8, 21), (14.4, 26)], .2)):  # dark cracks in the bright ice, thin at both ends
        W = spline([(x, 6.0 - 6.0 * min(1.2, math.hypot(x / 24, ((z + 2) / 34 - .45) * 2)) ** 2.2, z) for x, z in P], 3); n = len(W) - 1; tube('glow_n', W, [.02 + w * math.sin(pi * i / n) for i in range(n + 1)], 4, caps=False)


def throne():
    """the seat of the Yeti King: a heap of glacier ice he broke himself, hides thrown over it, the tusks of mammoths stuck round it (one is
    broken), behind it a low wall of leaning slabs with light in its cracks; plunder lies where it fell. 38 wide, 29 high"""
    q = random.Random(1); F = Field((-22, -14, -5), (22, 11, 28), .5, 1)
    for c, r, h, l, n in (((-5.6, -3, 0), 7.4, 1.9, (0, 0), 7), ((6.4, -1.4, 0), 8.2, 2.4, (0, 0), 7), ((-1, 1.6, 0), 8.6, 4.4, (.2, 0), 7), ((.6, 3.4, 0), 6.6, 6.6, (0, 0), 6), ((2.2, -8.4, 0), 4.6, 1.0, (0, 0), 6)):  # the heap: ledges, not stairs
        P = [(c[0] + math.cos(a) * r * k * q.uniform(.86, 1.12), c[1] + math.sin(a) * r * .74 * k * q.uniform(.86, 1.12), z + q.uniform(-.35, .35) * (z > 0)) for a in [2 * pi * (j + q.uniform(-.25, .25)) / n for j in range(n)] for k, z in ((1.12, -5), (.94, h))]; F.hull('ice', P, .5, .3, warp=.3, size=3)
    block(F, (-7.4, 1.6, 0), 2.6, 10.6, (-.4, .4), 41, k=.9); block(F, (7.8, 2.2, 0), 3.0, 9.4, (.8, .2), 42, k=.9, n=6)
    for x, r, h, l in ((-13.4, 3.6, 14, -3.6), (-7.6, 4.0, 18.6, -2.2), (-1.8, 4.4, 20.4, -.9), (4.6, 4.2, 22.6, 1.0), (10.4, 3.6, 16.8, 2.8), (15.2, 3.0, 10.4, 3.6)):  # the leaning wall behind
        block(F, (x, 8 + abs(x) * .06, 0), r, h, (l, 1.0), int(500 + x * 3), n=5, k=.8, z0=-5)
    for x, z0, z1, w, b in ((-4.9, 8, 18.4, .55, .5), (1.6, 13, 20.6, .6, -.5), (7.6, 7.4, 17.4, .7, .5), (-10.8, 4, 11, .45, -.4)):
        cleft(F, x, lambda x, z: 5.0 + abs(x) * .05, z0, z1, w, 3.6, b, int(x * 3 + 50))
    drift(F, -13, -7, 6, 1.4); drift(F, 13.6, -6, 6.4, 1.8); DRIFT[0] = 0; body(F, 3000, lambda x, y, z: (z > -2.4) & (y < 9.5))
    for c, r, m, rz, rx in (((-.4, 4.9, 13.4), (4.8, 6.0, .9), 'fur', 4, 76), ((-2.6, 3.7, 10.0), (3.0, 3.8, .8), 'fur_g', 14, 70), ((.4, 1.2, 7.1), (6.2, 3.8, 1.1), 'fur_l', 6, 4), ((-2.4, -2.4, 6.0), (4.2, 2.8, .8), 'fur', -18, 30), ((3.2, -3.4, 4.7), (3.8, 3.2, .8), 'fur_g', 24, 26), ((-.8, -6.4, 2.9), (4.8, 3.4, .7), 'fur', -8, 22), ((-7.8, 1.6, 10.9), (2.6, 3.2, .8), 'fur_g', 10, 4), ((8.6, 2, 9.7), (3.0, 2.8, .8), 'fur', -14, 4)):
        pelt(c, r, m, rz, rx)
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
    # the depth: a bowl of broken facets, brightest behind the back of the beast, down to navy at its rim
    nu, nv = 26, 18; V = []; T = []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu * 2 - 1, j / nv; x = u * 24; z = -2 + 34 * v; r = min(1.2, math.hypot(u, (v - .45) * 2)); V.append((x + q.uniform(-.55, .55), 6.4 - 6.0 * r ** 2.2 + q.uniform(-.35, .35), z + q.uniform(-.6, .6)))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; b = a + nu + 1; T += [(a, a + 1, b + 1), (a, b + 1, b)] if (i + j) % 2 else [(a, a + 1, b), (a + 1, b + 1, b)]
    L = []
    for t in T:
        c = sum((Vector(V[i]) for i in t), Vector()) / 3; dx, dz = (c.x + .6) / 1.75, c.z - 20.5; w = math.atan2(dz, dx); L.append((math.hypot(dx, dz) * (1 + .13 * math.sin(3 * w + 1) + .1 * math.sin(7 * w)) + q.uniform(-.5, .5), t))
    L.sort(); n = len(L)
    for m, a, b in (('glow', 0, .17), ('glow_m', .17, .34), ('glow_d', .34, .52), ('glow_n', .52, .74), ('abyss', .74, 1)):
        P = [t for _, t in L[int(a * n):int(b * n)]]; use = sorted({i for t in P for i in t}); k = {v: i for i, v in enumerate(use)}; add(m, [V[i] for i in use], [tuple(k[i] for i in t) for t in P])
    # the beast, its side to the hall, its head to the left: 28 long, 23 high, 6 deep
    F = Field((-20, -4.6, -1), (14, 5.4, 26), .36, 5); B = lambda c, r, k=1.6, m='mam', **a: F.ball(m, c, r, k, **a)
    B((-3.6, .4, 16.6), (5.6, 2.9, 6.0)); B((1.4, .4, 13.4), (8, 3.2, 5.6)); B((7.8, .4, 11.6), (4.6, 2.8, 5.2)); B((0, .4, 10), (6.4, 2.7, 3.4))
    B((-10.6, .4, 16.2), (3.0, 2.2, 4.0), 1.2); B((-9.9, .4, 20.4), (2.2, 1.7, 1.9), 1.2); B((-12.2, .4, 14.2), (1.9, 1.6, 2.6), 1.0)
    F.tube('mam', spline([(-12.6, .4, 15.4), (-14.2, .3, 11.4), (-14.8, 0, 7.4), (-14.0, -.4, 4.0), (-14.8, -.8, 2.4), (-16.4, -1, 2.8)], 3), [1.9, 1.8, 1.7, 1.55, 1.45, 1.35, 1.25, 1.15, 1.05, .98, .9, .82, .74, .66, .58, .5], .9)
    for x, y, x1, r in ((-5.4, -1.5, -5.8, 1.9), (-2.4, 2.1, -1.6, 1.8), (7.0, -1.4, 8.4, 2.0), (4.6, 2.2, 5.2, 1.8)):
        F.tube('mam', [(x, y, 11), (x * .98, y * 1.1, 6), (x1, y * 1.1, 3), (x1, y * 1.1, -.4)], [r * 1.35, r, r * .78, r * .98], 1.0)
    F.ball('mam_d', (-8.4, -2.0, 16.4), (1.2, .5, 2.2), .3); F.tube('mam', [(11.6, .4, 13), (13, .3, 9.6), (12.8, .2, 6)], [.8, .45, .2], .8)
    F.ball('mam_l', (-10, .4, 21.2), (1.9, 1.5, 1.4), .3); F.ball('hole', (-12.2, -1.36, 15.3), (.3, .26, .34), .05)
    tone = lambda T, c, n, op, th, near=None: np.where((T == 'mam') & ((n[:, 2] < -.25) | (c[:, 1] > 1.2) | (c[:, 2] < 5.5)), 'mam_d', T)
    fr = lambda x, z: surf(F, x, z=z); body(F, 2300, lambda x, y, z: (z > .2) & (y < 3.4), tone)
    def coat(m, n, X, Z, L0, L1, w, lean, back=.05):  # locks in the field of the flank: long ones first
        for k in range(n):
            x = X[0] + (X[1] - X[0]) * (k + q.uniform(.1, .9)) / n; z = Z(x) + q.uniform(-.9, .9); y = fr(x, z)
            if y is not None and y < 2:
                lock(m, (x, y - .02, z), (lean + q.uniform(-.25, .25), -.1, -1), q.uniform(L0, L1), w * q.uniform(.75, 1.3))
    belly = lambda x: 9.4 + .25 * math.sin(x * 1.3)
    coat('mam_d', 30, (-9, 11), lambda x: belly(x) - .4, 3.6, 6.2, .72, .12); coat('mam', 34, (-9.4, 11.4), lambda x: belly(x) + 2.6, 3, 5, .7, .15); coat('mam_l', 22, (-8.6, 10.6), lambda x: 14.6 - max(0, x) * .24, 2.4, 4.6, .62, .22)
    coat('mam', 26, (-8.4, 10), lambda x: 17.4 - max(0, x + 1) * .42, 2.2, 3.8, .66, .25); coat('mam_l', 14, (-7.6, 1.4), lambda x: 20.2 - abs(x + 3.4) * .3, 1.8, 3.2, .55, .3)
    coat('mam_d', 9, (-12.6, -9), lambda x: 13.6, 1.8, 3.6, .5, .1); coat('mam_l', 8, (-12.2, -8.6), lambda x: 19.6, 1.4, 2.8, .45, .2)
    for x in (-5.6, 7.4):
        coat('mam_d', 7, (x - 1.9, x + 2.1), lambda x: 6.6, 2.2, 3.6, .55, .05)
    for k in range(16):  # the crest against the light
        x = -10.8 + k * 1.35; z = surf(F, x, y=.4)
        if z:
            lock('mam_d' if k % 3 else 'mam_l', (x, .3, z - .5), (1, 0, .3 - k * .03), q.uniform(1.6, 2.8), .55, .6)
    for s, P in ((-1, [(-11.6, -1.0, 13.0), (-12.8, -2.4, 9.4), (-15.6, -3.8, 6.6), (-19.2, -4.0, 6.8), (-21.0, -3.0, 10.0), (-20.0, -1.8, 13.4)]), (1, [(-11.8, 1.6, 13.2), (-13.8, 2.4, 9.8), (-16.8, 2.0, 8.2), (-19.0, .8, 10.2), (-18.6, -.2, 13.2)])):
        tuskcurve(P, .98 if s < 0 else .85)
    trapper(14.4, -2.4, .9, 7.0, 0, 1); trapper(17.4, -3.6, .9, 6.6, 1, 2); trapper(20.2, -1.8, .9, 8.0, 2, 3)
    # the ice round it: thick rolls over the hollow, jambs, lumps frozen over its feet and its rump
    F = Field((-34, -10, -5), (34, 8, 39), .65, 9); N = 11; P = [(-24.4 * math.cos(pi * k / N) * (1 + .05 * math.sin(k * 2.3)), 1.4 + .8 * math.sin(k * 1.9), -2 + 34 * math.sin(pi * k / N) ** .62) for k in range(N + 1)]
    F.tube('ice', P, [4.8, 4.0, 3.6, 3.7, 4.2, 3.4, 4.2, 3.6, 4.0, 3.8, 4.6, 5.2], 1, warp=1.0, size=7); F.tube('ice', [(-30, 3, -5), (-29.4, 3, 12), (-23, 3, 27), (0, 3, 35), (23, 3, 27), (29.4, 3, 12), (30, 3, -5)], 4, 2, warp=.8, size=9)
    for x, w, L_ in ((-15, 3, 3.6), (-4, 3.4, 2.6), (8, 4.4, 4.6), (16.6, 3, 8)):
        lip(F, x, -1.8, 29.6 - .032 * x * x, w, 2, q, 3, L_)
    F.ball('ice', (0, 1.6, -1.2), (24, 6, 2.9), 1.4, warp=.5, size=6)  # the dark ice its feet stand in
    for c, r in (((-9.4, -2.4, .4), (3.6, 2.4, 3.4)), ((10.6, -1.4, 1), (2.6, 2.2, 6.6)), ((2.4, -3.0, .2), (3.4, 2, 2.4)), ((-19, -3.4, 0), (4, 3, 4))):
        F.ball('ice', c, r, 1.6, warp=.5, size=4)
    block(F, (-26.6, -2.8, 0), 2.8, 11, (1.2, .3), 601, z0=-5); block(F, (26.4, -2, 0), 3.4, 17, (-1.4, .4), 602, z0=-5); block(F, (20.6, -5.4, 0), 2, 5, (-.4, -.4), 603, z0=-5); drift(F, -15, -6.4, 7, 1.4); drift(F, 7, -6, 8, 1.0)
    body(F, 2500, lambda x, y, z: (z > -3) & (y < 4.6) & (z < 37))
    for P, w in (([(-17.4, 22), (-13, 19.4), (-13.8, 24), (-9, 26.6)], .3), ([(17.6, 20), (13.4, 16.4), (14, 12), (10.6, 9.4)], .34), ([(13.4, 16.4), (9.6, 20.4), (10.4, 24.4)], .22)):  # cracks, thin at both ends
        n = len(P); W = [w * v for v in ((0, 1, .7, 0) if n == 4 else (0, 1, 0))]
        for i in range(n - 1):
            a, b = Vector(P[i]), Vector(P[i + 1]); e = (b - a).normalized(); s = Vector((-e.y, e.x)); u, v = W[i], W[i + 1]; y = 3.2; add('ice_l', [(p.x, y, p.y) for p in (a - s * u, a + s * u, b + s * v, b - s * v)], [(0, 1, 2, 3)])


def furbed():
    """a sleeping place, 14 wide: soft hides thrown one over another in a hollow of the snow"""
    for c, r, m, rz, rx in (((-3, 2.8, .4), (4.4, 2.4, 1.6), 'fur', 14, 6), ((3.2, 2.6, .6), (3.8, 2.4, 1.7), 'fur_l', -20, 4), ((-5, -1, .3), (2.5, 3.4, 1.3), 'fur_g', 10, 0), ((5, -1, .3), (2.4, 3.2, 1.2), 'fur', -10, 0), ((.4, -.4, .4), (4.4, 3.0, .7), 'fur_l', 24, 0), ((-1.8, -3.2, .3), (3.6, 2.2, .8), 'fur', -12, 5), ((3, -3.8, .2), (2.8, 2.0, .7), 'fur_g', 20, 5)):
        pelt(c, r, m, rz, rx)


def bones():
    """clean old bones on the snow: a ribcage, an ibex skull, long bones"""
    q = random.Random(5); W = spline([(-4.6, 1.4, .5), (-2, .6, 1.2), (1.6, .8, 1.0), (4.4, 2.2, .3)], 3); tube('bone', W, .28, 5)
    for k in range(6):
        p = W[1 + k * 1] if k < 9 else W[-1]; h = 2.5 * math.sin((k + 1.5) / 8 * pi)
        for s in (-1, 1):
            tube('bone', [p, p + Vector((.1, s * h * .8, h * .55)), p + Vector((.3, s * h * .95, -.2)), p + Vector((.4, s * h * .5, -p.z - .5))], [.17, .18, .14, .06], 4, caps=False)
    M = at(-1.4, -3.4, .1, rz=-30); ball('bone', (0, .4, .8), (.75, .9, .7), 7, 4, M); box('bone', (0, -.8, .5), (.75, 1.6, .6), M)
    for s in (-1, 1):
        box('hole', (s * .5, -.2, .85), (.3, .34, .32), M); tube('tusk_d', spline([(s * .4, .7, 1.3), (s * 1.0, 1.4, 2.8), (s * 1.7, 3.0, 3.0), (s * 2.0, 4.0, 1.8)], 2), [.32, .3, .26, .22, .16, .1, .02], 5, M=M)
    bones_((3, -2.4, .05), 6, 8, 2.4)


def tracks():
    """prints of a yeti pressed into the snow: a dark sole, a darker heel, five toes; at most .1 high"""
    for k in range(6):
        s = 1 if k % 2 else -1; M = at(s * 2.0 + .5 * math.sin(k), -13 + k * 5.4, 0, rz=s * -9 + 5 * math.sin(k)); w = lambda f, z, m, y=0: add(m, [(math.cos(a) * (1.15 + .32 * math.sin(a)) * f, math.sin(a) * 1.7 * f + y, z) for a in [2 * pi * j / 10 for j in range(10)]], [tuple(range(10))], False, M)
        w(1, .06, 'print'); w(.7, .09, 'print_d', -.12)
        for t in range(4):
            x = -1.15 + t * .76; y = 2.05 + (0, .34, .36, .02)[t]; add('print_d', [(x + math.cos(a) * .36, y + math.sin(a) * (.62 if a < pi else .36), .08) for a in [2 * pi * j / 7 for j in range(7)]], [tuple(range(7))], False, M)


# ------------------------------------------------------------------------------------------------------- the Wolf Den
def bank(P, cuts, seed):
    """a bank of old ice with burrows melted into it; cuts = [(centre, radii)]"""
    b = bmesh.new()
    for p in P:
        b.verts.new(p)
    r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=list(set(r['geom_interior'] + r['geom_unused'])), context='VERTS'); b.verts.index_update()
    body = ([v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces]); b.free(); carve('ice_d', 'abyss', body, [(c, r, (0, 0, 0)) for c, r in cuts])


def mouth(x, y, z, w, h, seed, ms=('fur', 'fur_l', 'fur_d')):
    """the lip of a burrow: furs trodden out over the sill, a broken brow of ice with icicles over it"""
    q = random.Random(seed); shag((x, y + 1.4, z), (w * .92, 3.0), .9, seed, ms, None, 2, 1.8, (pi * .98, pi * 2.02))
    tuft_ = max(3, int(w * 1.1))
    for k in range(tuft_):
        u = (k + .5) / tuft_ * 2 - 1; zz = z + .5 + h * 1.95 * math.sqrt(max(0, 1 - (u * .92) ** 2)); L = q.uniform(.5, 1) * h * .62 * (.45 + .55 * abs(u)); icicle((x + u * w * .96, y - .35, zz + .5), L, .26 + L * .11, 'ice_l' if k % 2 else 'ice')
    P = [(x - math.cos(t) * w * 1.08, y + .5 + .4 * math.sin(t * 3), z + .4 + math.sin(t) ** .8 * h * 2.02) for t in [pi * k / 7 for k in range(8)]]; tube('ice', P, [w * f * q.uniform(.8, 1.2) for f in (.2, .17, .14, .13, .15, .13, .17, .2)], 6)


def packden():
    """the pack's great burrow: old ice bulges out of the wall and hangs over like a breaking wave; under it a deep dark hole full of hides, two more
    mouths 11 and 14 up, a frozen stream falls between them. 62 wide, 34 high"""
    q = random.Random(14); F = Field((-34, -13, -5), (34, 20, 35), .62, 14)
    F.hull('ice', [(x, y, z) for x, y in ((-31, 4), (-25, -3), (-8, -5), (9, -5.4), (25, -3), (31, 4), (28, 18), (-28, 18)) for z in (-6, 12)] + [(x, y, z) for x, y in ((-27, 5), (-16, -.6), (0, -2), (17, -.4), (27, 5), (24, 18), (-24, 18)) for z in (24, 30)], 1, .8, warp=1.3, size=9)
    for x, y, z, w, d in ((-22, -2.4, 24, 8, 5), (-10, -5.2, 26, 9, 6.4), (3, -6.8, 28.4, 8, 6.6), (14, -4.8, 25.4, 8, 6), (24, -1.6, 24, 7, 5)):  # the breaking wave under the ceiling
        F.ball('ice', (x, y + 1.8, z + 2.6), (w, d, 5.2), 2.4, warp=.8, size=6); lip(F, x, y - .6, z - 1.2, w * .72, d * .6, q, 4, 9 if x < -4 or x > 8 else 5)
    B = (((-13.6, -4, 1.0), 9.4, 9.4, 16), ((13.4, -4.4, 11.6), 5.0, 4.4, 10), ((23.4, -2, 14.2), 3.6, 3.4, 8), ((22, -3.6, .6), 4.2, 3.8, 9))  # sill, half width, height, depth
    for (x, y, z), w, h, d in B:
        F.put(lambda X, Y, Z, x=x, y=y, z=z, w=w, h=h, d=d: (np.sqrt(((X - x) / (w * np.clip(1 - (Y - y) / d * .35, .4, 1.1))) ** 2 + ((Z - z) / (h * np.where(Z > z, 1, .16))) ** 2 + (np.maximum(0, Y - y - d * .55) / (d * .45)) ** 2) - 1) * h * .8, (x - w * 1.15, y - 6, z - h * .3), (x + w * 1.15, y + d, z + h * 1.1), 'hole', .9, warp=.4, size=4, cut=True)
    for x, r, m in ((-1.6, 1.4, 0), (1.2, 2.2, 1), (4.4, 1.7, 0), (6.8, 1.0, 1)):  # the stream
        F.tube('ice', [(x * .8, -3, 29), (x * .8, -7, 25), (x * .7, -6.2, 19), (x * .9 + .5, -6.4, 11), (x * 1.1, -7.4, 4), (x * 1.5, -10.4, -4)], [r * .8, r, r * .8, r * .9, r * 1.2, r * 2], .7, warp=.3, size=4)
    cleft(F, 2.8, -7.4, 5, 18, .7, 3, .5, 5); cleft(F, -.6, -7.2, 12, 23, .5, 2.6, -.4, 8)
    for x, y, r, h in ((-28, -4.4, 7, 3), (5, -10, 5, 1), (15, -8, 6, 1.6), (31, -3, 6, 3)):
        drift(F, x, y, r, h)
    F.snow((-20, 0, 12), (8, 6, 4), 1.2)
    deep = lambda T, c, n, op, th, near=None: np.where((T == 'hole') & (c[:, 1] < 1.0), 'abyss', ice_tone(T, c, n, op, th, near))
    body(F, 3500, lambda x, y, z: (z > -3) & (y < 14) & (abs(x) < 33) & (z < 33), deep)
    for k, ((x, y, z), w, h, d) in enumerate(B):
        wolfbed((x, y - .8, z - .1), w * .88, 60 + k)
    lantern((-19.6, -6.4, .9), 1.7); tube('bone', [(-8.6, -8.6, .5), (-6.6, -9.4, .6)], .3, 5)


def burrow():
    """a single burrow under a worn hump of ice, 20 wide, full of hides"""
    F = Field((-13, -10, -4), (13, 12, 14), .5, 2)
    F.ball('ice', (0, 3.6, 0), (10.6, 8, 11), 1, warp=.9, size=6); F.ball('ice', (-7.4, 0, 0), (4, 4, 5), 2); F.ball('ice', (7.6, .4, 0), (3.6, 4, 7), 2); F.ball('ice', (0, -1.8, 8), (6, 3, 2.2), 2, warp=.4)
    F.put(lambda X, Y, Z: (np.sqrt((X / (4.8 * np.clip(1 - (Y + 4) / 26, .5, 1.1))) ** 2 + ((Z - .4) / np.where(Z > .4, 5, .8)) ** 2 + (np.maximum(0, Y - 2) / 6) ** 2) - 1) * 4, (-6, -9, -1), (6, 8, 6), 'hole', .8, warp=.3, size=3, cut=True)
    for x, L in ((-4.4, 1.5), (-3, .9), (-.7, 2.1), (1.5, 1.1), (3.9, 1.9)):
        F.hang.append(((x, -3.8 + abs(x) * .16, 6.6 - .06 * x * x), L, .42, (0, 0)))
    F.snow((0, 3, 11), (8, 6, 3), 1.1); drift(F, -8, -4, 5, 1.6); drift(F, 8, -3.6, 5, 1.2)
    body(F, 720, lambda x, y, z: (z > -2.4) & (y < 8)); wolfbed((0, -4.2, .2), 4.4, 9, ('fur_g', 'fur_l', 'fur'))


def ice_tone(T, c, n, op, th, near=None):
    """deep navy in the crevices, blue on the body, light only on thin ribs and on what looks up (`near` evens the shade out over neighbours)"""
    o = T.copy(); i = T == 'ice'; up = n[:, 2]; k = near(np.clip(op, 0, 1) * 1.0 + up * .55 - n[:, 0] * .22 - np.clip(th - .6, 0, .4) * .5, 3)
    s = T == 'snow'; o[s & (up < .05)] = 'ice_d'; o[i] = 'ice_d'; o[i & (k > .86)] = 'ice'; o[i & (k > 1.32)] = 'ice_l'; o[i & (k < .34)] = 'abyss'
    r = T == 'rock'; o[r & (k < .62)] = 'rock_d'; o[(r & (up > .74)) | (r & (up > .55) & (op > 1))] = 'snow'
    if DRIFT[0]:
        o[(c[:, 2] < 2.3) & (up > .4) & (i | s | r)] = 'snow'
    g = T == 'glow'; o[g & (op > .3)] = 'glow_m'; o[g & (op > .6)] = 'glow_d'; o[g & (op > .86)] = 'ice_d'
    return o


def body(F, tris, keep=None, tone=ice_tone, flat=False, calm=1):
    """puts a Field and its icicles into the model; keep(x, y, z) -> what stays (the rest is inside the rock or under the ground)"""
    for m, (V, Q, N) in F.mesh(tris, (lambda c, n: keep(c[:, 0], c[:, 1], c[:, 2])) if keep else None, tone, flat, calm).items():
        m = MERGE.get(NOW[0], {}).get(m, m); o = len(G.setdefault(m, ([], []))[0]); add(m, V, Q, not flat)
        if N:
            NR.setdefault(m, {}).update({o + i: v for i, v in enumerate(N)})
    for p, L, r, bend in F.hang:
        icicle(p, L, r, 'ice', 5 if L > 5 else 4, bend, 'ice_l')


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
    DRIFT[0] = 1; F.ball(m, (x, y, -1.2), (r, r * .72, h + 1.2), k, warp=.35, size=5)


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
    body(F, 620, lambda x, y, z: (z > -2.6) & (y < 5))


def stone():
    """a tower of dark split rock under snow, 20 wide, 30 high"""
    q = random.Random(77); F = Field((-13, -8, -5), (13, 8, 34), .5, 77)
    for c, r, h, l in (((-5.4, 1, 0), 4.6, 15, (-.8, 0)), ((1, 2.4, 0), 5.2, 30, (1, .8)), ((6.6, 1.4, 0), 4.2, 20, (.8, .4)), ((-1.4, -2.8, 0), 3.4, 8.4, (-.4, -.4)), ((4.6, -3, 0), 2.6, 5, (.4, -.4))):
        block(F, c, r, h, l, int(800 + c[0] * 10), n=6, z0=-6, m='rock', k=.8, soft=.25)
    for x, z in ((1, 20), (6.4, 13), (-4.4, 9)):
        F.hang.append(((x, -2.2, z), 3.4, .5, (0, 0)))
    drift(F, -4, -4.6, 7, 2.2); drift(F, 6, -4.4, 6, 1.6); body(F, 850, lambda x, y, z: (z > -3) & (y < 5.5), flat=True)


def pelt(c, r, m, rz=0, rx=0, seed=None, n=13):
    """a soft hide thrown over what lies there: a low lobed cushion with a shaggy rim"""
    q = random.Random(seed if seed is not None else int(c[0] * 37 + c[1] * 11 + c[2] * 5)); M = at(*c, rz=rz, rx=rx); ph = q.uniform(0, 6); vs = [(0, 0, r[2])]; J = [q.uniform(.86, 1.14) for _ in range(n)]
    for k, h in ((.42, .94), (.78, .66), (1.0, .16), (1.12, -.35), (.8, -.7)):
        for j in range(n):
            a = 2 * pi * j / n; w = k * (1 + .13 * math.sin(2 * a + ph) + .07 * math.sin(5 * a + ph)) * (J[j] if k > .9 else 1) * (1 + (.12 if j % 2 else -.1) * (k == 1.12)); vs.append((math.cos(a) * r[0] * w, math.sin(a) * r[1] * w, r[2] * h * (1 + q.uniform(-.14, .14))))
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(4) for j in range(n)]
    add(m, vs, F, True, M)


def lock(m, p, d, L, w, droop=.5):
    """a lock of long hair: flat, bent down by its weight, a sharp end"""
    p = Vector(p); d = Vector(d).normalized(); e = d.cross(Vector((0, 1, 0))); e = e.normalized() if e.length > .05 else Vector((1, 0, 0)); o = Vector((0, -.16 * w - .06, 0)); a = p + d * L * .45; b = p + d * L + Vector((0, 0, -droop * L * .3))
    add(m, [p - e * w * .8, p + o, p + e * w * .8, a - e * w, a + o * 1.8, a + e * w, b], [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 6), (4, 5, 6)], True)


def trapper(x, y, z, h, pose, seed):
    """one of the three lost trappers (secret W24): hood, pack, long coat; pose 0 leans on his staff, 1 cowers over the lantern, 2 shields his eyes"""
    s = h / 6; F = Field((-3, -3, -.6), (3, 3, 7.4), .2, seed); f = lambda P: [(a, b, c) for a, b, c in P]; low = pose == 1
    zt = 2.6 if low else 4.0; lean = (.5, .9, -.25)[pose]
    F.tube('cloak', f([(0, 0, .2), (lean * .3, 0, zt * .5), (lean, 0, zt)]), [1.15 if low else .95, 1.0, .72], .3); F.ball('cloak', (lean, -.05, zt + .95), (.66, .72, .8), .3); F.tube('cloak', [(lean - .1, .5, zt + 1.4), (lean + .2, .9, zt + .7)], [.4, .15], .3)
    F.ball('cloak_l', (lean - .1, .95, zt - .5), (.72, .6, 1.0), .12); F.tube('cloak_l', [(lean - .9, .95, zt + .5), (lean + .8, .95, zt + .55)], .3, .1); F.ball('hole', (lean + (-.2 if pose == 2 else .1), -.62, zt + .9), (.4, .3, .46), .1)
    A = (((-.7, -.1, 3.7), (-1.4, -.8, 2.9), (-1.7, -1.1, 3.5)), ((.4, -.4, 2.3), (.2, -1.4, 1.6), (.5, -1.8, 1.4)), ((-.8, -.2, 3.8), (-1.6, -.7, 4.4), (-.8, -1.2, 5.3)))[pose]
    F.tube('cloak', A, [.42, .36, .26], .2); F.tube('cloak', [(lean + .6, 0, zt - .2), (lean + 1.1, -.3, zt - 1.3), (lean + .8, -.8, zt - 1.8)], [.42, .36, .26], .2)
    M = at(x, y, z, s=s)
    for m, (V, Q, N) in F.mesh(300, lambda c, n: c[:, 2] > .1).items():
        add(m, V, Q, True, M)
    if pose == 0:
        tube('cloak_l', [(-1.75, -1.15, 0), (-1.65, -1.1, 6.6)], .12, 4, M=M)
    if pose == 1:
        lantern((.2, -1.9, 0), .85, M)


def rift():
    """behind the stacks: the wall of the shaft is split to the open sky, so the highest nest stands against the light; 34 wide, 58 high"""
    q = random.Random(66); F = Field((-19, -6, -6), (19, 8, 60), .75, 66); C = [(-1.6, 12, .4), (-.6, 18, 2.0), (1.2, 24, 3.4), (-.4, 31, 5.4), (1.0, 38, 7.6), (.2, 45, 8.8), (.8, 52, 9.6), (.4, 64, 10)]
    for s in (-1, 1):  # both lips of the rift: split blocks, one behind another
        for k, z in enumerate((-6, 5, 16, 26, 36, 46)):
            i = min(range(len(C)), key=lambda j: abs(C[j][1] - z - 6)); x0 = C[i][0] + s * (C[i][2] + q.uniform(-.7, .9)); P = [(x0 + s * dx + q.uniform(-.6, .6), y + q.uniform(-.7, .7), z + dz + q.uniform(-1.4, 1.4)) for dx in (0, 10) for y in (-3 + (k % 2) * 1.4, 7) for dz in (-1.5, 13)]; F.hull('rock' if k < 4 else 'ice', P, .3, .25, warp=.35, size=3.4)
            F.snow((x0 + s * 3, -1.6, z + 12), (5, 4, 3), 1.5)
    F.hull('rock', [(x, y, z) for x in (-9, 9) for y in (-2, 7) for z in (-7, 11)], .4, .3, warp=.5)
    body(F, 1100, lambda x, y, z: (z > -4) & (y < 6) & (z < 58), flat=True)
    N = 9
    for m, y, a, b in (('sky_d', 5.4, 10, 32), ('sky', 5.4, 32, 60)):
        add(m, [(x, y, z + 1.6 * math.sin(x * .6)) for z in (a, b) for x in [-13 + 26 * i / N for i in range(N + 1)]], [(i, i + 1, N + 2 + i, N + 1 + i) for i in range(N)])


def wolfbed(c, r, seed, M=('fur', 'fur_l', 'fur_g')):
    """soft hides one over another in a burrow, spilling over its sill; c = the middle of the sill, r = half width"""
    q = random.Random(seed); x, y, z = c; h = .5 + .07 * r
    for k, (dx, dy, dz, f, g, rx) in enumerate(((0, 5.0, 1.0, .85, .5, 0), (-.45, 2.6, .7, .6, .42, 6), (.42, 2.2, .7, .62, .4, 6), (-.2, -.3, .35, .62, .34, 14), (.5, -.7, .15, .44, .3, 16))):
        pelt((x + dx * r, y + dy, z + dz), (r * f, 1 + r * g, h), M[k % 3], q.uniform(-24, 24), rx, seed * 7 + k, 11)


def ground(name):
    """flat things made for their place in the cave (x, -z, height of the floor in the game's studs; from ground.json, see ground.py):
    broken floes and tongues of snow along the shore of the ice, so the steps of the terrain do not show; the trodden way to the throne"""
    D = json.load(open(os.path.join(HERE, 'ground.json'))); q = random.Random(len(name)); H = D['height']; st = D['step']; half = D['half']
    def z(x, y):
        v = [H.get(f'{int(round((x + dx + half) / st))},{int(round((-y + dy + half) / st))}') for dx, dy in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2))]; v = [w for w in v if w is not None]; return max(v) if v else None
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
            plate('snow', c - nrm * q.uniform(.6, 1.8), t.length * q.uniform(.62, .85), q.uniform(1.7, 3.0), r + q.uniform(-.25, .25), q.uniform(.16, .3), 9)  # the snow bank
            if q.random() < .8:
                plate('ice', c + nrm * q.uniform(1.6, 3.6), q.uniform(1.4, 3.0), q.uniform(1.0, 2.0), r + q.uniform(-.7, .7), q.uniform(.12, .26), q.choice((5, 6, 7)), 'ice_l')
            if q.random() < .5:
                plate('ice_d', c + nrm * q.uniform(4, 7.5), q.uniform(1.0, 2.6), q.uniform(.9, 1.7), q.uniform(0, 3), q.uniform(.08, .16), q.choice((5, 6)), 'ice_l')


MODELS = {k: globals()[k] for k in 'fall_great fall_left fall_right arch column curtain shards hump stone'.split()}
MODELS |= {f'icicles_0{v + 1}': (lambda v=v: icicles(v)) for v in (0, 1)} | {f'serac_0{v}': (lambda v=v: serac(v)) for v in (1, 2)} | {f'floe_0{v + 1}': (lambda v=v: floe(v)) for v in (0, 1, 2)}
MODELS |= {f'ground_{k}': (lambda k=k: ground(k)) for k in ('lake', 'brook', 'pond', 'path')}
MODELS |= {k: globals()[k] for k in 'camp fangs door icehole needles crag bivouac shaft rift throne mammoth furbed bones tracks packden burrow'.split()}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


ROUGH = {'Ice': .3, 'Glass': .1, 'Metal': .45, 'Snow': 1}


def export(name):
    pre = f'cave_grotto_{name}' if name[-1].isdigit() else f'cave_grotto_{name}_01'
    bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); NR.clear(); DRIFT[0] = 0; NOW[0] = name; MODELS[name](); total = big = 0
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


for name in (sys.argv[1].split(',') if len(sys.argv) > 1 else MODELS):
    export(name)
